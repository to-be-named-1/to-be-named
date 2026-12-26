"""Reading node code into contracts from its source text, without executing it.

The rules are those of the Python interface in the IR specification, `docs/ir/03-node-types.md`.
"""

import ast
import builtins
import datetime
import math
import re
from collections.abc import Iterable
from dataclasses import MISSING, dataclass, field
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import Any, Literal, cast, overload

from shadouf.ir.reader.contract import CodeNodeContract, Gpu, Input, Json, MemoryClass, NodeTypeContract, Output, Plan
from shadouf.ir.reader.errors import Code, ContractError, Diagnostic

_IDENTIFIER = re.compile(r"[a-z][a-z0-9_]{0,62}")
_NOT_IDENTIFIERS = frozenset(
    "false in null true as break const continue else for function if import let loop package namespace return var "
    "void while y n yes no on off".split()
)
_MEMORY_QUANTITY = re.compile(r"[1-9][0-9]*(Ki|Mi|Gi|Ti)")
# The largest integer the YAML subset holds, on either side of zero (docs/ir/02-yaml-subset.md).
_LARGEST_INTEGER = 2**53 - 1
# The longest duration that a parameter holds (docs/ir/03-node-types.md, Parameters).
_LONGEST_DURATION = datetime.timedelta(days=106_751)

# Every name a reader recognizes, by the dotted path it is imported from.
_KNOWN = {
    "builtins.str": "str",
    "builtins.int": "int",
    "builtins.float": "float",
    "builtins.bool": "bool",
    "datetime.datetime": "datetime",
    "datetime.date": "date",
    "datetime.timedelta": "timedelta",
    "typing.Annotated": "Annotated",
    "typing.Literal": "Literal",
    "typing.Sequence": "Sequence",
    "typing.Mapping": "Mapping",
    "collections.abc.Sequence": "Sequence",
    "collections.abc.Mapping": "Mapping",
    "dataclasses.dataclass": "dataclass",
    "ibis.Table": "ibis",
    "ibis.expr.types.Table": "ibis",
    "polars.LazyFrame": "polars_lazy",
    "polars.DataFrame": "polars_frame",
    "pyarrow.Table": "arrow",
    "pandas.DataFrame": "pandas",
    "shadouf.sdk.nodes.ArrowStream": "arrow_stream",
    "shadouf.sdk.nodes.node": "node",
    "shadouf.sdk.nodes.Value": "Value",
    "shadouf.sdk.nodes.SecretHandle": "SecretHandle",
    **{
        f"shadouf.sdk.nodes.{marker}": marker
        for marker in (
            "Minimum Maximum Pattern Title Column ColumnSelector Binding Secret Grouping Order Seed SideEffectTarget"
        ).split()
    },
}
# Modules whose names a reader recognizes rather than looks for in the root. The SDK is named in full: the namespace
# shadouf also holds the platform's plugin packages, such as shadouf.nodes, which a root may contain.
_RECOGNIZED_MODULES = (
    "shadouf.sdk",
    "typing",
    "collections",
    "datetime",
    "dataclasses",
    "ibis",
    "polars",
    "pyarrow",
    "pandas",
)
_PRIMITIVES = {
    "str": {"type": "string"},
    "int": {"type": "integer"},
    "float": {"type": "number"},
    "bool": {"type": "boolean"},
    "datetime": {"type": "string", "format": "date-time"},
    "timedelta": {"type": "string", "format": "duration"},
    "date": {"type": "string", "format": "date"},
}
# The table classes a reader recognizes. Eager code takes and returns only ArrowStream; the classes of Arrow,
# Polars and pandas are recognized so that a reader can reject them on an eager port, naming ArrowStream.
type _TableClass = Literal["ibis", "polars_lazy", "arrow_stream", "arrow", "polars_frame", "pandas"]
_TABLES_OF_PLAN = {Plan.IBIS: ("ibis",), Plan.POLARS: ("polars_lazy",), None: ("arrow_stream",)}
_PLAN_NAMES = {Plan.IBIS: "an Ibis plan", Plan.POLARS: "a Polars plan"}
_TABLE_NAMES = {
    "ibis": "ibis.Table",
    "polars_lazy": "polars.LazyFrame",
    "arrow_stream": "shadouf.sdk.nodes.ArrowStream",
    "arrow": "pyarrow.Table",
    "polars_frame": "polars.DataFrame",
    "pandas": "pandas.DataFrame",
}
_CONSTRAINTS = ("Minimum", "Maximum", "Pattern", "Title")
_FORMATS = ("Column", "ColumnSelector", "Binding", "Secret")
_ROLES = ("Grouping", "Order", "Seed", "SideEffectTarget")
_DECORATOR_ARGUMENTS = ("plan", "version", "title", "tags", "gpu", "memory_class", "memory_overhead", "dialects")
# Decorator arguments written as members of the SDK's enums, such as MemoryClass.SPILLING, never as strings.
_VOCABULARIES: dict[str, type[StrEnum]] = {"plan": Plan, "gpu": Gpu, "memory_class": MemoryClass}
# Decorator arguments that only node types state, named like the fields only a node type's contract holds.
_NODE_TYPE_ONLY = frozenset(f.name for f in NodeTypeContract.own_fields())


type Kind = Literal["node_type", "code_node"]
"""What a reader reads code as: node types, which state what only node types state, or code nodes, for which
those arguments are ignored."""


@dataclass(frozen=True)
class Reading[C: CodeNodeContract]:
    """The contracts read from the node code under a root, and the errors found in it.

    A contract is given only for a node read without errors, from a file that has no errors of its own.
    """

    contracts: tuple[C, ...]
    diagnostics: tuple[Diagnostic, ...]

    def checked(self) -> tuple[C, ...]:
        """Return the contracts, or raise ContractError with every error if any was found."""
        if self.diagnostics:
            raise ContractError(self.diagnostics)
        return self.contracts


@overload
def read(
    root: Path, paths: Iterable[Path] | None = None, *, kind: Literal["node_type"]
) -> Reading[NodeTypeContract]: ...
@overload
def read(
    root: Path, paths: Iterable[Path] | None = None, *, kind: Literal["code_node"]
) -> Reading[CodeNodeContract]: ...
def read(root: Path, paths: Iterable[Path] | None = None, *, kind: Kind) -> Reading[Any]:
    """Read the nodes in Python files under a root.

    Args:
        root: The directory on Python's import path, such as a plugin package's `src` folder or a project's
            `code/` folder. Names are followed into modules within it.
        paths: The files whose nodes to read; every Python file under the root when None.
        kind: Whether the nodes are read as node types or as code nodes.

    Raises:
        ValueError: A path is not under the root.
    """
    reader = _Reader(root.resolve(), kind)
    files = sorted(reader.root.rglob("*.py")) if paths is None else sorted(Path(p).resolve() for p in paths)
    for path in files:
        if not path.is_relative_to(reader.root):
            raise ValueError(f"{path} is not under the root {reader.root}")
    contracts: list[CodeNodeContract] = []
    for path in files:
        module = reader.module_at(path)
        if module is None:
            continue
        found = reader.read_nodes(module)
        # A file with errors of its own, such as an import that cannot work, gives no contracts. Its nodes are
        # still read, so that every error in it is reported; all of its own errors exist once it is loaded.
        if not any(d.path == module.path for d in reader.load_diagnostics):
            contracts.extend(found)
    # Files sort by their path as a string, which every reader can reproduce, rather than part by part.
    diagnostics = sorted(
        {*reader.diagnostics, *reader.load_diagnostics},
        key=lambda d: (d.path.as_posix(), d.line, d.column, d.code, d.node or "", d.field or ""),
    )
    return Reading(tuple(contracts), tuple(diagnostics))


# A module-level binding of a name.
@dataclass(frozen=True)
class _Import:
    module: str
    node: ast.AST
    bare: bool = False


@dataclass(frozen=True)
class _ImportFrom:
    module: str
    name: str
    node: ast.AST


@dataclass(frozen=True)
class _Definition:
    node: ast.TypeAlias | ast.ClassDef


@dataclass(frozen=True)
class _Other:
    node: ast.AST


type _Binding = _Import | _ImportFrom | _Definition | _Other


@dataclass
class _Module:
    name: str
    path: PurePosixPath
    tree: ast.Module
    bindings: dict[str, list[_Binding]] = field(default_factory=dict[str, list[_Binding]])
    # Bindings in statements that may not run, or may run only in part, which are never followed.
    conditional: dict[str, list[_Binding]] = field(default_factory=dict[str, list[_Binding]])


# What a name or annotation resolves to.
@dataclass(frozen=True)
class _Known:
    path: str


@dataclass(frozen=True)
class _RootModule:
    name: str


@dataclass(frozen=True)
class _Local:
    module: _Module
    node: ast.TypeAlias | ast.ClassDef


type _Symbol = _Known | _RootModule | _Local

_MUTABLE = (_Known("builtins.list"), _Known("builtins.dict"))


# Types, as an annotation describes them.
@dataclass(frozen=True)
class _Primitive:
    kind: str


@dataclass(frozen=True)
class _Literal:
    members: tuple[Json, ...]
    kind: str


@dataclass(frozen=True)
class _Sequence:
    item: _Type


@dataclass(frozen=True)
class _Mapping:
    value: _Type


@dataclass(frozen=True)
class _Table:
    kind: _TableClass


@dataclass(frozen=True)
class _Optional:
    inner: _Type


@dataclass(frozen=True)
class _Value:
    inner: _Type


@dataclass(frozen=True)
class _Marker:
    kind: str
    args: tuple[Any, ...]
    keywords: dict[str, Any]
    node: ast.AST
    # Where the marker is written, which for one in a type alias may be another module than the parameter's.
    scope: _Scope


@dataclass(frozen=True)
class _Annotated:
    inner: _Type
    markers: tuple[_Marker, ...]


@dataclass(frozen=True)
class _Class:
    module: _Module
    node: ast.ClassDef


@dataclass(frozen=True)
class _NoneType:
    pass


@dataclass(frozen=True)
class _SecretHandle:
    pass


type _Type = (
    _Primitive
    | _Literal
    | _Sequence
    | _Mapping
    | _Table
    | _Optional
    | _Value
    | _Annotated
    | _Class
    | _NoneType
    | _SecretHandle
)


# A plan argument that is written but cannot be read. Checks that depend on the plan are skipped, rather than
# made as if the node ran eager code, which would ask for tables of another kind.
@dataclass(frozen=True)
class _UnreadPlan:
    pass


type _PlanRead = Plan | None | _UnreadPlan


@dataclass
class _Scope:
    module: _Module
    node: str | None = None
    field: str | None = None


class _Reader:
    def __init__(self, root: Path, kind: Kind) -> None:
        self.root = root
        self.kind = kind
        self.modules: dict[Path, _Module | None] = {}
        self.diagnostics: list[Diagnostic] = []
        # Errors found while loading a module, which no later step may discard.
        self.load_diagnostics: list[Diagnostic] = []

    def report(self, scope: _Scope, at: ast.AST, code: Code, message: str) -> None:
        self.diagnostics.append(_diagnostic(scope, at, code, message))

    def report_load(self, scope: _Scope, at: ast.AST, code: Code, message: str) -> None:
        self.load_diagnostics.append(_diagnostic(scope, at, code, message))

    # Modules.

    def module_at(self, path: Path) -> _Module | None:
        """Load the file at an absolute path under the root as a module, parsed once per read, and record its bindings.

        Example: <root>/pkg/__init__.py -> _Module(name="pkg", path=PurePosixPath("pkg/__init__.py")); a file that
        does not parse -> None, with a syntax.invalid error.
        """
        if path in self.modules:
            return self.modules[path]
        relative = path.relative_to(self.root)
        parts = list(relative.with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        posix = PurePosixPath(relative.as_posix())
        try:
            tree = ast.parse(path.read_bytes(), filename=str(posix))
        except SyntaxError as error:
            self.modules[path] = None
            message = f"the file does not parse: {error.msg}"
            line, column = error.lineno or 1, error.offset or 1
            self.load_diagnostics.append(Diagnostic(posix, line, column, None, None, Code.SYNTAX_INVALID, message))
            return None
        except RecursionError, MemoryError:
            # The parser gives up on source nested beyond its stack, such as a very long chain of operators.
            self.modules[path] = None
            message = "the file is nested too deeply to read"
            self.load_diagnostics.append(Diagnostic(posix, 1, 1, None, None, Code.LIMIT_NESTING, message))
            return None
        module = _Module(".".join(parts), posix, tree)
        self.modules[path] = module
        self._bind(module, tree.body)
        return module

    def module_named(self, name: str) -> _Module | None:
        """Find the module of a dotted name within the root, in the order Python looks for it.

        Example: "pkg.sub" -> the module of <root>/pkg/sub/__init__.py, else of <root>/pkg/sub.py, else the
        namespace package <root>/pkg/sub/; none of them -> None.
        """
        base = self.root.joinpath(*name.split("."))
        for path in (base / "__init__.py", base.with_suffix(".py")):
            if path.is_file():
                return self.module_at(path.resolve())
        if name and base.is_dir():
            return self._namespace(base.resolve(), name)
        return None

    def _namespace(self, directory: Path, name: str) -> _Module:
        # A directory without __init__.py is a namespace package, as in Python: it binds no names of its own, and
        # its submodules are reached through it.
        module = self.modules.get(directory)
        if module is None:
            path = PurePosixPath(directory.relative_to(self.root).as_posix())
            module = _Module(name, path, ast.Module(body=[], type_ignores=[]))
            self.modules[directory] = module
        return module

    def _bind(self, module: _Module, body: list[ast.stmt], *, conditional: bool = False) -> None:
        """Record how each top-level name of a module is bound, without resolving any of them.

        Example: `import pyarrow as pa` -> bindings["pa"] == [_Import("pyarrow")]; the same in a `try` ->
        conditional["pa"] == [_Import("pyarrow")]; `import pkg.a` and `import pkg.b` -> one binding of pkg.
        """
        scope = _Scope(module)
        bindings = module.conditional if conditional else module.bindings

        def add(name: str, binding: _Binding) -> None:
            bindings.setdefault(name, []).append(binding)

        for statement in body:
            match statement:
                case ast.Import(names=names):
                    for alias in names:
                        if alias.asname:
                            add(alias.asname, _Import(alias.name, statement))
                            continue
                        bound = alias.name.split(".")[0]
                        # Python binds the top-level package to the same module for every import without `as`.
                        if not any(isinstance(b, _Import) and b.bare for b in bindings.get(bound, ())):
                            add(bound, _Import(bound, statement, bare=True))
                case ast.ImportFrom(names=names):
                    source = self._absolute(module, statement)
                    if source is None and not conditional:
                        message = "the relative import reaches outside its package or the root"
                        self.report_load(scope, statement, Code.IMPORT_OUTSIDE_ROOT, message)
                    for alias in names:
                        if alias.name == "*":
                            self.report_load(
                                scope, statement, Code.IMPORT_STAR, "a wildcard import hides the names it binds"
                            )
                        elif source is not None:
                            add(alias.asname or alias.name, _ImportFrom(source, alias.name, statement))
                        elif conditional:
                            # Like any import under a condition, one that cannot work matters only if its name is used.
                            add(alias.asname or alias.name, _Other(statement))
                case ast.TypeAlias(name=ast.Name(id=name)):
                    add(name, _Definition(statement))
                case ast.ClassDef(name=name):
                    add(name, _Definition(statement))
                case ast.FunctionDef(name=name) | ast.AsyncFunctionDef(name=name):
                    add(name, _Other(statement))
                case ast.Assign(targets=targets):
                    for target in targets:
                        for name_node in ast.walk(target):
                            # `ibis.options.interactive = True` reads the name ibis and binds nothing.
                            if isinstance(name_node, ast.Name) and isinstance(name_node.ctx, ast.Store):
                                add(name_node.id, _Other(statement))
                case ast.AnnAssign(target=ast.Name(id=name)):
                    add(name, _Other(statement))
                case ast.If(test=test, body=inner) if _is_type_checking(test):
                    self._bind(module, inner)
                case (
                    ast.If()
                    | ast.Try()
                    | ast.TryStar()
                    | ast.With()
                    | ast.AsyncWith()
                    | ast.For()
                    | ast.AsyncFor()
                    | ast.While()
                    | ast.Match()
                ):
                    self._bind_under_condition(module, statement)
                case _:
                    pass

    def _bind_under_condition(self, module: _Module, statement: ast.stmt) -> None:
        """Record every name that a statement such as `if`, `try`, `with` or a loop binds, at any depth.

        Example: `for day in days: ...` -> conditional["day"] == [_Other(...)].
        """
        # A list of what is left rather than recursion, since each `elif` is nested in the one before it.
        pending: list[ast.AST] = [statement]
        while pending:
            node = pending.pop()
            match node:
                case (
                    ast.Import()
                    | ast.ImportFrom()
                    | ast.TypeAlias()
                    | ast.ClassDef()
                    | ast.FunctionDef()
                    | ast.AsyncFunctionDef()
                    | ast.Assign()
                    | ast.AnnAssign()
                ):
                    self._bind(module, [node], conditional=True)
                    continue
                case ast.Lambda():
                    continue
                case ast.comprehension(iter=source, ifs=tests):
                    # Its loop's names are its own, unlike a name that `:=` binds in it.
                    pending += [source, *tests]
                    continue
                case (
                    ast.Name(id=name, ctx=ast.Store())
                    | ast.ExceptHandler(name=str(name))
                    | ast.MatchAs(name=str(name))
                    | ast.MatchStar(name=str(name))
                    | ast.MatchMapping(rest=str(name))
                ):
                    module.conditional.setdefault(name, []).append(_Other(node))
                case _:
                    pass
            pending.extend(ast.iter_child_nodes(node))

    def _absolute(self, module: _Module, statement: ast.ImportFrom) -> str | None:
        """Return the absolute name of the module an import names, resolving a relative import as Python does.

        Example: `from ..common import Flag` in pkg/sub/mod.py -> "pkg.common"; in mod.py directly in the root ->
        None, since it reaches outside.
        """
        if statement.level == 0:
            return statement.module or ""
        is_package = module.path.name == "__init__.py"
        # The root's own __init__.py has the empty name and belongs to no package.
        names = module.name.split(".") if module.name else []
        package = names if is_package else names[:-1]
        if statement.level > len(package):
            return None
        base = package[: len(package) - (statement.level - 1)]
        return ".".join([*base, *([statement.module] if statement.module else [])])

    # Names.

    def resolve(self, scope: _Scope, module: _Module, expression: ast.expr, stack: tuple[str, ...]) -> _Symbol | None:
        """Resolve a name or a dotted attribute in a module to what it stands for.

        Example: `pa.Table` after `import pyarrow as pa` -> _Known("pyarrow.Table"); a class of the root -> _Local.
        """
        match expression:
            case ast.Name(id=name):
                return self._resolve_name(scope, module, name, expression, stack)
            case ast.Attribute(value=value, attr=attribute):
                owner = self.resolve(scope, module, value, stack)
                match owner:
                    case _Known(path=path):
                        return _Known(f"{path}.{attribute}")
                    case _RootModule(name=name) if _recognized(f"{name}.{attribute}"):
                        return _Known(f"{name}.{attribute}")
                    case _RootModule(name=name):
                        return self._resolve_in(scope, name, attribute, expression, stack)
                    case None:
                        return None
                    case _:
                        self.report(scope, expression, Code.ANNOTATION_UNSUPPORTED, "an attribute of a definition")
                        return None
            case _:
                self.report(scope, expression, Code.ANNOTATION_UNSUPPORTED, "the expression is not a name")
                return None

    def _resolve_name(
        self, scope: _Scope, module: _Module, name: str, at: ast.AST, stack: tuple[str, ...]
    ) -> _Symbol | None:
        """Resolve one name through a module's bindings, following imports into modules within the root.

        Example: "Sequence" after `from collections.abc import Sequence` -> _Known("collections.abc.Sequence");
        "Flag" after `from .common import Flag` -> the _Local type alias defined in pkg/common.py.
        """
        key = f"{module.name}:{name}"
        if key in stack:
            self.report(scope, at, Code.IMPORT_CYCLE, f"{name} refers back to itself through imports")
            return None
        stack = (*stack, key)
        if name in module.conditional:
            message = f"{name} is bound under a condition in {module.path}; bind it once, outside any condition"
            self.report(scope, at, Code.NAME_CONDITIONAL, message)
            return None
        bindings = module.bindings.get(name)
        if not bindings:
            if name in vars(builtins):
                return _Known(f"builtins.{name}")
            self.report(scope, at, Code.ANNOTATION_UNRESOLVED, f"{name} is not imported or defined in {module.path}")
            return None
        if len(bindings) > 1:
            other = _Scope(module, scope.node, scope.field)
            self.report(other, bindings[1].node, Code.NAME_REBOUND, f"{name} is bound more than once in the module")
            return None
        match bindings[0]:
            case _Import(module=target):
                if _recognized(target):
                    return _Known(target)
                # `import shadouf.sdk.nodes` binds shadouf, which holds the SDK whether or not the root holds it.
                if self.module_named(target) is not None or _holds_recognized(target):
                    return _RootModule(target)
                self.report(scope, at, Code.IMPORT_OUTSIDE_ROOT, f"{target} is neither recognized nor within the root")
                return None
            case _ImportFrom(module=source, name=imported):
                if _recognized(f"{source}.{imported}"):
                    return _Known(f"{source}.{imported}")
                return self._resolve_in(scope, source, imported, at, stack)
            case _Definition(node=node):
                return _Local(module, node)
            case _Other(node=ast.Assign() | ast.AnnAssign()):
                message = f"{name} is assigned; write a type alias with a type statement"
                self.report(scope, at, Code.ALIAS_ASSIGNMENT, message)
                return None
            case _:
                self.report(scope, at, Code.ANNOTATION_UNSUPPORTED, f"{name} is not a type")
                return None

    def _resolve_in(self, scope: _Scope, source: str, name: str, at: ast.AST, stack: tuple[str, ...]) -> _Symbol | None:
        """Resolve a name inside a module of the root: a name the module binds, or one of its submodules.

        Example: ("pkg.common", "Flag") -> what Flag is bound to in pkg/common.py; ("pkg", "sub") ->
        _RootModule("pkg.sub").
        """
        module = self.module_named(source)
        if module is None:
            # Of a namespace that holds a recognized module, such as shadouf, name the module sought in it.
            missing = f"{source}.{name}" if _holds_recognized(source) else source
            self.report(scope, at, Code.IMPORT_OUTSIDE_ROOT, f"{missing} is neither recognized nor within the root")
            return None
        if name in module.bindings or name in module.conditional:
            return self._resolve_name(scope, module, name, at, stack)
        if self.module_named(f"{source}.{name}") is not None:
            return _RootModule(f"{source}.{name}")
        self.report(scope, at, Code.ANNOTATION_UNRESOLVED, f"{name} is not defined in {module.path}")
        return None

    def known(self, symbol: _Symbol | None) -> str | None:
        """Return the short kind of a recognized name, or None.

        Example: _Known("pyarrow.Table") -> "arrow"; _Known("typing.Optional") -> None.
        """
        return _KNOWN.get(symbol.path) if isinstance(symbol, _Known) else None

    def _refused(self, mark: int) -> bool:
        """Say whether the errors reported since a mark refuse a name for how the module binds it.

        What such a name stands for is unknown, so nothing else can be wrong with it where it is used.
        """
        return any(d.code in (Code.NAME_CONDITIONAL, Code.NAME_REBOUND) for d in self.diagnostics[mark:])

    def _may_be_node(self, module: _Module, expression: ast.expr) -> bool:
        """Say whether any binding of a name that does not resolve makes it stand for `node`.

        Example: `node` after `try: from shadouf.sdk.nodes import node` -> True.
        """
        return any(self.known(meaning) == "node" for meaning in self._meanings(module, expression, ()))

    def _meanings(
        self, module: _Module, expression: ast.expr | None, stack: tuple[str, ...]
    ) -> list[_Known | _RootModule]:
        """List what a name or a dotted attribute stands for through each of its bindings, reporting nothing.

        Where resolve() refuses a name bound more than once or under a condition, this follows every binding, to
        tell what the author meant by it.
        """
        match expression:
            case ast.Name(id=name):
                return self._meanings_of(module, name, stack)
            case ast.Attribute(value=value, attr=attribute):
                found: list[_Known | _RootModule] = []
                for owner in self._meanings(module, value, stack):
                    if isinstance(owner, _Known):
                        found.append(_Known(f"{owner.path}.{attribute}"))
                    elif _recognized(f"{owner.name}.{attribute}"):
                        found.append(_Known(f"{owner.name}.{attribute}"))
                    else:
                        found += self._meanings_in(owner.name, attribute, stack)
                return found
            case _:
                return []

    def _meanings_of(self, module: _Module, name: str, stack: tuple[str, ...]) -> list[_Known | _RootModule]:
        key = f"{module.name}:{name}"
        if key in stack:
            # A name that leads back to itself adds nothing.
            return []
        stack = (*stack, key)
        found: list[_Known | _RootModule] = []
        for binding in (*module.bindings.get(name, ()), *module.conditional.get(name, ())):
            match binding:
                case _Import(module=target):
                    recognized = _recognized(target)
                    found.append(_Known(target) if recognized else _RootModule(target))
                case _ImportFrom(module=source, name=imported):
                    if _recognized(f"{source}.{imported}"):
                        found.append(_Known(f"{source}.{imported}"))
                    else:
                        found += self._meanings_in(source, imported, stack)
                case _Other(node=ast.Assign(value=value) | ast.AnnAssign(value=value)):
                    found += self._meanings(module, value, stack)
                case _:
                    pass
        return list(dict.fromkeys(found))

    def _meanings_in(self, source: str, name: str, stack: tuple[str, ...]) -> list[_Known | _RootModule]:
        module = self.module_named(source)
        if module is not None and (name in module.bindings or name in module.conditional):
            return self._meanings_of(module, name, stack)
        return [_RootModule(f"{source}.{name}")]

    # Annotations.

    def type_of(
        self, scope: _Scope, module: _Module, annotation: ast.expr, stack: tuple[str, ...] = ()
    ) -> _Type | None:
        """Turn an annotation into the type tree that the rest of the reader matches on.

        Example: `Sequence[ArrowStream]` -> _Sequence(_Table("arrow_stream")); `pl.LazyFrame | None` ->
        _Optional(_Table("polars_lazy")).
        """
        match annotation:
            case ast.Constant(value=None):
                return _NoneType()
            case ast.Constant(value=str()):
                self.report(scope, annotation, Code.ANNOTATION_STRING, "write the annotation itself, not a string")
                return None
            case ast.BinOp(left=left, op=ast.BitOr(), right=right):
                first = self.type_of(scope, module, left, stack)
                second = self.type_of(scope, module, right, stack)
                if first is None or second is None:
                    return None
                if isinstance(second, _NoneType) and not isinstance(first, _NoneType):
                    return _Optional(first)
                self.report(scope, annotation, Code.ANNOTATION_UNSUPPORTED, "a union other than an optional input")
                return None
            case ast.Subscript(value=base, slice=index):
                return self._subscript(scope, module, annotation, base, index, stack)
            case ast.Name() | ast.Attribute():
                symbol = self.resolve(scope, module, annotation, stack)
                return self._named(scope, annotation, symbol, stack)
            case _:
                self.report(scope, annotation, Code.ANNOTATION_UNSUPPORTED, "the annotation is not a type")
                return None

    def _named(self, scope: _Scope, at: ast.expr, symbol: _Symbol | None, stack: tuple[str, ...]) -> _Type | None:
        """Turn a resolved name into a type: a primitive, a table class, a type alias's value or a local class.

        Example: _Known("builtins.str") -> _Primitive("str"); _Known("ibis.Table") -> _Table("ibis").
        """
        if symbol is None:
            return None
        kind = self.known(symbol)
        if kind in _PRIMITIVES:
            return _Primitive(kind)
        if kind == "SecretHandle":
            return _SecretHandle()
        if kind in _TABLE_NAMES:
            return _Table(cast(_TableClass, kind))
        match symbol:
            case _Local(module=module, node=ast.TypeAlias(type_params=[], value=value) as alias):
                key = f"{module.name}:type:{alias.name.id}"
                if key in stack:
                    self.report(scope, at, Code.IMPORT_CYCLE, "the type alias refers back to itself")
                    return None
                # The alias may be in another module, and an error in it is placed there.
                return self.type_of(_Scope(module, scope.node, scope.field), module, value, (*stack, key))
            case _Local(module=module, node=ast.ClassDef() as node):
                return _Class(module, node)
            case _Known(path="builtins.list" | "builtins.dict"):
                self.report(scope, at, Code.ANNOTATION_UNSUPPORTED, "use Sequence or Mapping, which are read-only")
                return None
            case _:
                self.report(
                    scope, at, Code.ANNOTATION_UNSUPPORTED, f"{ast.unparse(at)} has no counterpart in the profile"
                )
                return None

    def _subscript(
        self, scope: _Scope, module: _Module, at: ast.expr, base: ast.expr, index: ast.expr, stack: tuple[str, ...]
    ) -> _Type | None:
        """Type a subscripted annotation: Annotated, Literal, Sequence, Mapping or Value.

        Example: `Mapping[str, int]` -> _Mapping(_Primitive("int")); `Annotated[int, Minimum(0)]` ->
        _Annotated(_Primitive("int"), (<Minimum(0)>,)).
        """
        arguments = list(index.elts) if isinstance(index, ast.Tuple) else [index]
        symbol = self.resolve(scope, module, base, stack)
        if symbol is None:
            return None
        kind = self.known(symbol)
        if kind is None:
            hint = "use Sequence or Mapping, which are read-only" if symbol in _MUTABLE else "it is not recognized"
            self.report(scope, at, Code.ANNOTATION_UNSUPPORTED, f"{ast.unparse(base)} has no counterpart: {hint}")
            return None
        match kind, arguments:
            case "Annotated", [inner, *metadata] if metadata:
                inner_type = self.type_of(scope, module, inner, stack)
                markers = [self._marker(scope, module, item, stack) for item in metadata]
                if inner_type is None or None in markers:
                    return None
                return _Annotated(inner_type, tuple(m for m in markers if m is not None))
            case "Literal", members:
                return self._literal(scope, at, members)
            case "Sequence", [item]:
                item_type = self.type_of(scope, module, item, stack)
                return None if item_type is None else _Sequence(item_type)
            case "Mapping", [key, value]:
                key_type = self.type_of(scope, module, key, stack)
                value_type = self.type_of(scope, module, value, stack)
                if key_type is None or value_type is None:
                    return None
                if key_type != _Primitive("str"):
                    self.report(scope, key, Code.ANNOTATION_UNSUPPORTED, "a mapping's keys are strings")
                    return None
                return _Mapping(value_type)
            case "Value", [inner]:
                inner_type = self.type_of(scope, module, inner, stack)
                return None if inner_type is None else _Value(inner_type)
            case _:
                self.report(
                    scope, at, Code.ANNOTATION_UNSUPPORTED, f"{ast.unparse(at)} has no counterpart in the profile"
                )
                return None

    def _literal(self, scope: _Scope, at: ast.expr, members: list[ast.expr]) -> _Type | None:
        """Type a Literal whose members are distinct, and all strings or all integers.

        Example: `Literal["a", "b"]` -> _Literal(("a", "b"), "str"); `Literal["a", 1]` -> None, with literal.invalid.
        """
        values: list[Json] = []
        for member in members:
            try:
                values.append(_evaluate(member))
            except ValueError:
                self.report(scope, member, Code.LITERAL_INVALID, "a Literal member must be a string or an integer")
                return None
        kinds = {"bool" if isinstance(v, bool) else type(v).__name__ for v in values}
        if kinds not in ({"str"}, {"int"}):
            message = "the members of a Literal are all strings or all integers"
            self.report(scope, at, Code.LITERAL_INVALID, message)
            return None
        valid = True
        for index, (member, value) in enumerate(zip(members, values, strict=True)):
            if not _representable(value):
                self.report(scope, member, Code.LITERAL_INVALID, f"the member is {_UNREPRESENTABLE}")
                valid = False
            elif value in values[:index]:
                self.report(scope, member, Code.LITERAL_INVALID, f"{value!r} is repeated")
                valid = False
        return _Literal(tuple(values), kinds.pop()) if valid else None

    def _marker(self, scope: _Scope, module: _Module, item: ast.expr, stack: tuple[str, ...]) -> _Marker | None:
        """Read one marker of an Annotated annotation, checking its arguments.

        Example: `Minimum(0)` -> _Marker("Minimum", (0,), {}); `Column(of="data")` -> _Marker("Column", (),
        {"of": "data"}).
        """
        if not isinstance(item, ast.Call):
            self.report(scope, item, Code.MARKER_UNKNOWN, "Annotated metadata must be one of the SDK's markers")
            return None
        symbol = self.resolve(scope, module, item.func, stack)
        if symbol is None:
            return None
        kind = self.known(symbol)
        if kind not in (*_CONSTRAINTS, *_FORMATS, *_ROLES):
            self.report(scope, item, Code.MARKER_UNKNOWN, "Annotated metadata must be one of the SDK's markers")
            return None
        try:
            args = tuple(_evaluate(a) for a in item.args)
            keywords = {k.arg: _evaluate(k.value) for k in item.keywords if k.arg is not None}
        except ValueError:
            self.report(scope, item, Code.MARKER_INVALID_ARGUMENT, f"the arguments of {kind} must be literals")
            return None
        expected: dict[str, tuple[int, tuple[str, ...]]] = {
            "Minimum": (1, ()),
            "Maximum": (1, ()),
            "Pattern": (1, ()),
            "Title": (1, ()),
            "Column": (0, ("of",)),
            "ColumnSelector": (0, ("of",)),
        }
        count, names = expected.get(kind, (0, ()))
        valid = len(args) == count and len(item.keywords) == len(names) and set(keywords) == set(names)
        valid = valid and all(map(_representable, (*args, *keywords.values())))
        if valid and kind in ("Minimum", "Maximum"):
            valid = isinstance(args[0], int | float) and not isinstance(args[0], bool)
        elif valid and kind in ("Pattern", "Title"):
            valid = isinstance(args[0], str)
        elif valid and names:
            valid = isinstance(keywords["of"], str)
        if valid and kind == "Pattern":
            try:
                re.compile(str(args[0]))
            except re.error, OverflowError:
                # The second is for a repetition too large to count, such as a{99999999999}.
                valid = False
        if not valid:
            self.report(scope, item, Code.MARKER_INVALID_ARGUMENT, f"{kind} does not take these arguments")
            return None
        return _Marker(kind, args, keywords, item, scope)

    # Nodes.

    def read_nodes(self, module: _Module) -> list[CodeNodeContract]:
        """Read every node of a module: each module-level function decorated with node(...).

        Example: a module defining `@node(version=1) def combine(...)` -> [the contract of combine].
        """
        contracts: list[CodeNodeContract] = []
        top_level = set(map(id, module.tree.body))
        for function in ast.walk(module.tree):
            if not isinstance(function, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            scope = _Scope(module, function.name)
            start = len(self.diagnostics)
            # Reading recurses over the syntax tree, so an annotation nested deeply enough, such as a long chain of
            # unions, exhausts Python's stack; the function is then reported rather than the read failing.
            try:
                decorator = self._node_decorator(scope, module, function)
                if decorator is None:
                    continue
                if id(function) not in top_level:
                    self.report(scope, function, Code.NODE_NOT_MODULE_LEVEL, "a node is a module-level function")
                    continue
                if isinstance(function, ast.AsyncFunctionDef):
                    self.report(scope, function, Code.NODE_ASYNC_FUNCTION, "a node is not an async function")
                    continue
                if not module.name:
                    message = "an __init__.py directly in the root belongs to no module; move the node into a module"
                    self.report(scope, function, Code.MODULE_UNNAMED, message)
                    continue
                contract = self._read_node(scope, module, function, decorator, start)
            except RecursionError:
                self.report(scope, function, Code.LIMIT_NESTING, f"{function.name} is nested too deeply to read")
                continue
            if contract is not None:
                contracts.append(contract)
        return contracts

    def _node_decorator(
        self, scope: _Scope, module: _Module, function: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> ast.Call | None:
        """Return a function's node(...) decorator, or None when it has none.

        Example: `@node(version=1)` -> its ast.Call, also when `node` cannot be followed, with the error that says
        why; a bare `@node` -> None, with decorator.not_called.
        """
        found: ast.Call | None = None
        others: list[ast.expr] = []
        for decorator in function.decorator_list:
            target = decorator.func if isinstance(decorator, ast.Call) else decorator
            if not isinstance(target, ast.Name | ast.Attribute):
                others.append(decorator)
                continue
            # Any decorator is resolved to see whether it is node, but one that cannot be node must not produce
            # errors of its own, so the errors resolving it reports are dropped. Errors found while loading a module
            # it leads to are kept, since they go to load_diagnostics.
            silent = _Scope(module, scope.node)
            mark = len(self.diagnostics)
            symbol = self.resolve(silent, module, target, ())
            is_node = self.known(symbol) == "node"
            if symbol is None and self._may_be_node(module, target):
                is_node = True
            else:
                del self.diagnostics[mark:]
            if not is_node:
                others.append(decorator)
            elif isinstance(decorator, ast.Call):
                found = decorator
            else:
                self.report(scope, decorator, Code.DECORATOR_NOT_CALLED, "write node(...) with its arguments")
                return None
        if found is not None:
            for other in others:
                self.report(scope, other, Code.DECORATOR_UNSUPPORTED, "a node carries no decorator besides node")
        return found

    def _read_node(
        self, scope: _Scope, module: _Module, function: ast.FunctionDef, decorator: ast.Call, start: int
    ) -> CodeNodeContract | None:
        """Read one node function into its contract, or None when any error was reported since the start given.

        Example: `@node(version=1, memory_class=MemoryClass.FIXED) def combine(main: ArrowStream) -> ArrowStream`
        -> NodeTypeContract(function="combine", version=1, memory_class=MemoryClass.FIXED,
        inputs={"main": Input()}, outputs={"data": Output()}).
        """
        if not _is_identifier(function.name):
            self.report(scope, function, Code.NAME_INVALID, f"{function.name} is not an identifier of the IR")
        options = self._decorator_options(scope, module, decorator)
        written = {keyword.arg for keyword in decorator.keywords if not _is_none(keyword.value)}
        plan: _PlanRead = options.get("plan", _UnreadPlan() if "plan" in written else None)
        description, arg_descriptions = _docstring(ast.get_docstring(function))
        undescribable = f"the description is {_UNREPRESENTABLE}"
        if not _representable(description):
            self.report(scope, function.body[0], Code.DOCSTRING_INVALID, undescribable)

        arguments = function.args
        if arguments.vararg or arguments.kwarg:
            at = arguments.vararg or arguments.kwarg
            self.report(scope, at or function, Code.SIGNATURE_VARIADIC, "a node takes no *args or **kwargs")
        positional = [*arguments.posonlyargs, *arguments.args]
        defaults: list[ast.expr | None] = [None] * (len(positional) - len(arguments.defaults)) + list(
            arguments.defaults
        )
        inputs: dict[str, Input] = {}
        for argument, default in zip(positional, defaults, strict=True):
            port = self._input(_Scope(module, function.name, argument.arg), module, argument, default, plan)
            if port is not None:
                inputs[argument.arg] = port

        params: dict[str, dict[str, Json]] = {}
        roles: dict[str, str] = {}
        for argument, default in zip(arguments.kwonlyargs, arguments.kw_defaults, strict=True):
            argument_scope = _Scope(module, function.name, argument.arg)
            if not _representable(arg_descriptions.get(argument.arg)):
                self.report(argument_scope, function.body[0], Code.DOCSTRING_INVALID, undescribable)
            schema = self._parameter(argument_scope, module, argument, default, inputs, roles)
            if schema is not None:
                if argument.arg in arg_descriptions:
                    schema["description"] = arg_descriptions[argument.arg]
                params[argument.arg] = schema

        outputs, values = self._outputs(scope, module, function, plan)
        own: dict[str, Any] = {}
        if self.kind == "node_type":
            # An argument that is written but invalid has been reported already, so it is not reported as missing.
            for own_field in NodeTypeContract.own_fields():
                if own_field.name in options:
                    own[own_field.name] = options[own_field.name]
                elif own_field.name in written:
                    continue
                # Every field that only node types state is required today, so no test meets the other outcome.
                elif own_field.default is MISSING and own_field.default_factory is MISSING:  # pragma: no branch
                    message = f"a node type states {own_field.name}="
                    self.report(scope, decorator, Code.DECORATOR_MISSING_ARGUMENT, message)
        if len(self.diagnostics) > start:
            return None
        contract = NodeTypeContract if self.kind == "node_type" else CodeNodeContract
        return contract(
            **own,
            language="python",
            module=module.name,
            function=function.name,
            plan=options.get("plan"),
            title=options.get("title"),
            description=description,
            tags=tuple(options.get("tags", ())),
            gpu=options.get("gpu"),
            memory_overhead=options.get("memory_overhead"),
            dialects=tuple(options.get("dialects", ())),
            inputs=inputs,
            outputs=outputs,
            params=params,
            values=values,
            grouping=roles.get("Grouping"),
            order=roles.get("Order"),
            seed=roles.get("Seed"),
            side_effect_target=roles.get("SideEffectTarget"),
        )

    def _decorator_options(self, scope: _Scope, module: _Module, decorator: ast.Call) -> dict[str, Any]:
        """Read the node decorator's keyword arguments into checked literal values and enum members.

        Example: `node(plan=Plan.IBIS, tags=("joins",))` -> {"plan": Plan.IBIS, "tags": ["joins"]}.
        """
        options: dict[str, Any] = {}
        for argument in decorator.args:
            self.report(scope, argument, Code.DECORATOR_INVALID_ARGUMENT, "node takes keyword arguments only")
        for keyword in decorator.keywords:
            if keyword.arg is None:
                self.report(scope, keyword, Code.DECORATOR_INVALID_ARGUMENT, "node takes keyword arguments only")
                continue
            if keyword.arg not in _DECORATOR_ARGUMENTS:
                self.report(scope, keyword, Code.DECORATOR_UNKNOWN_ARGUMENT, f"node has no argument {keyword.arg}")
                continue
            if _is_none(keyword.value):
                # None is each argument's default in the decorator, so it reads as the argument left out.
                continue
            if self.kind == "code_node" and keyword.arg in _NODE_TYPE_ONLY:
                continue
            if keyword.arg in _VOCABULARIES:
                member = self._member(scope, module, keyword.arg, keyword.value)
                if member is not None:
                    options[keyword.arg] = member
                continue
            try:
                value = _evaluate(keyword.value)
            except ValueError:
                message = f"the argument {keyword.arg} must be a literal"
                self.report(scope, keyword.value, Code.DECORATOR_ARGUMENT_NOT_LITERAL, message)
                continue
            problem = _decorator_problem(keyword.arg, value)
            if problem is not None:
                self.report(scope, keyword.value, Code.DECORATOR_INVALID_VALUE, problem)
                continue
            options[keyword.arg] = list(value) if isinstance(value, tuple) else value
        plan_unread = "plan" not in options and any(
            keyword.arg == "plan" and not _is_none(keyword.value) for keyword in decorator.keywords
        )
        if options.get("dialects") and options.get("plan") != Plan.IBIS and not plan_unread:
            at = next(k for k in decorator.keywords if k.arg == "dialects")
            self.report(scope, at, Code.DECORATOR_DIALECTS_NOT_ALLOWED, "only an Ibis plan lists dialects")
        return options

    def _member(self, scope: _Scope, module: _Module, argument: str, expression: ast.expr) -> StrEnum | None:
        """Read a decorator argument written as a member of the SDK's enum for it, statically.

        Example: `MemoryClass.SPILLING` after `from shadouf.sdk.nodes import MemoryClass` -> MemoryClass.SPILLING;
        `"spilling"` -> None, with decorator.invalid_value.
        """
        vocabulary = _VOCABULARIES[argument]
        prefix = f"shadouf.sdk.nodes.{vocabulary.__name__}."
        if isinstance(expression, ast.Name | ast.Attribute):
            mark = len(self.diagnostics)
            symbol = self.resolve(scope, module, expression, ())
            if self._refused(mark):
                return None
            # Any other name that does not resolve is reported as a wrong value of the argument, not as an annotation.
            del self.diagnostics[mark:]
            if isinstance(symbol, _Known) and symbol.path.startswith(prefix):
                name = symbol.path.removeprefix(prefix)
                if name in vocabulary.__members__:
                    return vocabulary[name]
        members = [f"{vocabulary.__name__}.{name}" for name in vocabulary.__members__]
        message = f"{argument} is {', '.join(members[:-1])} or {members[-1]}"
        self.report(scope, expression, Code.DECORATOR_INVALID_VALUE, message)
        return None

    def _input(
        self, scope: _Scope, module: _Module, argument: ast.arg, default: ast.expr | None, plan: _PlanRead
    ) -> Input | None:
        """Read a parameter before `*` into an input port.

        Example: `more: Sequence[ArrowStream] = []` -> Input(optional=True, many=True).
        """
        if not _is_identifier(argument.arg):
            self.report(scope, argument, Code.NAME_INVALID, f"{argument.arg} is not an identifier of the IR")
        if argument.annotation is None:
            self.report(scope, argument, Code.ANNOTATION_MISSING, "an input is annotated with a table type")
            return None
        kind = self.type_of(scope, module, argument.annotation)
        if kind is None:
            return None
        optional = many = False
        match kind:
            case _Table():
                table = kind
                if default is not None:
                    self.report(scope, default, Code.INPUT_INVALID_DEFAULT, "a required input has no default")
            case _Optional(inner=_Table() as table):
                optional = True
                if not (isinstance(default, ast.Constant) and default.value is None):
                    message = "an optional input has the default None"
                    self.report(scope, default or argument, Code.INPUT_INVALID_DEFAULT, message)
            case _Sequence(item=_Table() as table):
                many, optional = True, default is not None
                if default is not None and _literal_or_none(default) not in ([], ()):
                    self.report(scope, default, Code.INPUT_INVALID_DEFAULT, "an input with many edges defaults to []")
            case _Annotated():
                self.report(scope, argument.annotation, Code.MARKER_NOT_ALLOWED, "markers do not annotate inputs")
                return None
            case _:
                message = "a parameter before * is an input, annotated with a table type"
                self.report(scope, argument.annotation, Code.INPUT_NOT_TABLE, message)
                return None
        if not isinstance(plan, _UnreadPlan) and table.kind not in _TABLES_OF_PLAN[plan]:
            self.report(scope, argument.annotation, Code.INPUT_WRONG_TABLE_TYPE, _table_message(plan))
            return None
        return Input(optional=optional, many=many)

    def _parameter(
        self,
        scope: _Scope,
        module: _Module,
        argument: ast.arg,
        default: ast.expr | None,
        inputs: dict[str, Input],
        roles: dict[str, str],
    ) -> dict[str, Json] | None:
        """Read a keyword-only parameter into its schema in the parameter profile, recording any role it marks.

        Example: `batch: Annotated[int, Minimum(1)] = 500` -> {"type": "integer", "minimum": 1, "default": 500}.
        """
        if not _is_identifier(argument.arg):
            self.report(scope, argument, Code.NAME_INVALID, f"{argument.arg} is not an identifier of the IR")
        if argument.annotation is None:
            self.report(scope, argument, Code.ANNOTATION_MISSING, "a parameter is annotated")
            return None
        kind = self.type_of(scope, module, argument.annotation)
        if kind is None:
            return None
        markers: tuple[_Marker, ...] = ()
        if isinstance(kind, _Annotated):
            kind, markers = kind.inner, kind.markers
        at = argument.annotation
        if _holds_table(kind):
            self.report(scope, at, Code.PARAMETER_TABLE_TYPE, "a table type marks an input, which comes before *")
            return None
        if isinstance(kind, _SecretHandle):
            if not any(marker.kind == "Secret" for marker in markers):
                message = "a SecretHandle parameter is annotated Annotated[SecretHandle, Secret()]"
                self.report(scope, at, Code.ANNOTATION_UNSUPPORTED, message)
                return None
            schema: dict[str, Json] | None = {"type": "string"}
        else:
            schema = self._schema(scope, at, kind, nested=False)
        if schema is None:
            return None
        if not self._apply_markers(kind, markers, schema, inputs):
            return None
        for marker in markers:
            if marker.kind in _ROLES:
                if not _role_fits(marker.kind, kind, schema):
                    message = f"{marker.kind} marks {_ROLE_TARGETS[marker.kind]}"
                    self.report(marker.scope, marker.node, Code.MARKER_NOT_ALLOWED, message)
                elif marker.kind in roles:
                    message = f"{marker.kind} marks one parameter of a node"
                    self.report(marker.scope, marker.node, Code.ROLE_DUPLICATE, message)
                else:
                    roles[marker.kind] = argument.arg
        if default is not None:
            value = self._default(scope, module, default, kind)
            if value is _MISSING:
                return None
            problem = _violation(value, schema)
            if problem is not None:
                code = Code.DEFAULT_TYPE_MISMATCH if problem.startswith("is not") else Code.DEFAULT_VIOLATES_CONSTRAINT
                self.report(scope, default, code, f"the default {problem}")
                return None
            if not _representable(value):
                message = f"the default holds {_UNREPRESENTABLE}"
                self.report(scope, default, Code.DEFAULT_VIOLATES_CONSTRAINT, message)
                return None
            schema["default"] = value
        return schema

    def _schema(self, scope: _Scope, at: ast.expr, kind: _Type, *, nested: bool) -> dict[str, Json] | None:
        """Map a type onto the parameter profile; markers are applied to the outer type by the caller.

        Example: _Sequence(_Primitive("str")) -> {"type": "array", "items": {"type": "string"}}.
        """
        match kind:
            case _Primitive(kind=name):
                return dict(_PRIMITIVES[name])
            case _Literal(members=members, kind=member_kind):
                return {"type": "string" if member_kind == "str" else "integer", "enum": list(members)}
            case _Sequence(item=item):
                items = self._schema(scope, at, item, nested=True)
                return None if items is None else {"type": "array", "items": items}
            case _Mapping(value=value):
                values = self._schema(scope, at, value, nested=True)
                return None if values is None else {"type": "object", "additionalProperties": values}
            case _Annotated(inner=inner, markers=markers) if nested:
                schema = self._schema(scope, at, inner, nested=True)
                if schema is None:
                    return None
                for marker in markers:
                    if marker.kind not in _CONSTRAINTS:
                        message = f"{marker.kind} annotates a parameter, not the items or values of a collection"
                        self.report(marker.scope, marker.node, Code.MARKER_NOT_ALLOWED, message)
                        return None
                return schema if self._apply_markers(inner, markers, schema, {}) else None
            case _:
                self.report(
                    scope, at, Code.ANNOTATION_UNSUPPORTED, f"{ast.unparse(at)} has no counterpart in the profile"
                )
                return None

    def _apply_markers(
        self,
        kind: _Type,
        markers: tuple[_Marker, ...],
        schema: dict[str, Json],
        inputs: dict[str, Input],
    ) -> bool:
        """Add the constraints and formats of a parameter's markers to its schema; return False after an error.

        Example: `Column(of="data")` on a str parameter -> the schema gains {"format": "column", "of": "data"}.
        """
        seen: set[str] = set()
        formats = [m for m in markers if m.kind in _FORMATS]
        if len(formats) > 1:
            self.report(formats[1].scope, formats[1].node, Code.MARKER_CONFLICT, "a parameter has at most one format")
            return False
        for marker in markers:
            if marker.kind in seen:
                self.report(marker.scope, marker.node, Code.MARKER_DUPLICATE, f"{marker.kind} appears more than once")
                return False
            seen.add(marker.kind)
            if marker.kind in _ROLES:
                continue
            if not _marker_fits(marker.kind, kind):
                message = f"{marker.kind} annotates {_MARKER_TARGETS[marker.kind]}"
                self.report(marker.scope, marker.node, Code.MARKER_NOT_ALLOWED, message)
                return False
            match marker.kind:
                case "Minimum":
                    schema["minimum"] = marker.args[0]
                case "Maximum":
                    schema["maximum"] = marker.args[0]
                case "Pattern":
                    schema["pattern"] = marker.args[0]
                case "Title":
                    schema["title"] = marker.args[0]
                case "Column" | "ColumnSelector":
                    source = marker.keywords["of"]
                    port = inputs.get(source)
                    if port is None:
                        message = f"{source} is not an input of this node"
                        self.report(marker.scope, marker.node, Code.COLUMN_UNKNOWN_INPUT, message)
                        return False
                    if port.optional or port.many:
                        message = f"{source} must be a required input with a single edge"
                        self.report(marker.scope, marker.node, Code.COLUMN_INVALID_INPUT, message)
                        return False
                    schema.pop("items", None)
                    schema["format"] = "column" if marker.kind == "Column" else "column_selector"
                    schema["of"] = source
                case _:  # Binding and Secret
                    schema["format"] = marker.kind.lower()
        return True

    def _default(self, scope: _Scope, module: _Module, default: ast.expr, kind: _Type) -> Json:
        """Evaluate a parameter's default statically, into the IR's data model.

        Example: `timedelta(days=7, hours=12)` -> "P7DT12H"; `[date(2026, 1, 31)]` -> ["2026-01-31"]; `(1, 2)` ->
        [1, 2].
        """
        if isinstance(kind, _Annotated):
            kind = kind.inner
        if _holds_time(kind):
            match kind, default:
                case _Sequence(item=item), ast.List(elts=elements) | ast.Tuple(elts=elements):
                    values = [self._default(scope, module, element, item) for element in elements]
                    return _MISSING if any(value is _MISSING for value in values) else values
                case _Mapping(value=item), ast.Dict(keys=keys, values=elements):
                    return self._mapping_default(scope, module, keys, elements, item)
                case _Sequence() | _Mapping(), _:
                    message = f"the default is written as a {'list' if isinstance(kind, _Sequence) else 'mapping'}"
                    self.report(scope, default, Code.DEFAULT_TYPE_MISMATCH, message)
                    return _MISSING
                case _:
                    pass
        if kind == _Primitive("datetime"):
            self.report(scope, default, Code.DEFAULT_NOT_ALLOWED, "a date-time has no default")
            return _MISSING
        if kind == _SecretHandle():
            self.report(scope, default, Code.DEFAULT_NOT_ALLOWED, "a secret parameter has no default")
            return _MISSING
        if kind in (_Primitive("date"), _Primitive("timedelta")):
            expected = "date" if kind == _Primitive("date") else "timedelta"
            if isinstance(default, ast.Call):
                mark = len(self.diagnostics)
                if self.known(self.resolve(scope, module, default.func, ())) == expected:
                    return self._built_default(scope, default, expected)
                if self._refused(mark):
                    return _MISSING
            message = f"the default is written {expected}(...) with literal arguments"
            self.report(scope, default, Code.DEFAULT_TYPE_MISMATCH, message)
            return _MISSING
        try:
            value = _evaluate(default)
        except ValueError:
            self.report(scope, default, Code.DEFAULT_NOT_LITERAL, "the default is a literal")
            return _MISSING
        return _json(value)

    def _mapping_default(
        self, scope: _Scope, module: _Module, keys: list[ast.expr | None], elements: list[ast.expr], kind: _Type
    ) -> Json:
        """Evaluate a mapping whose values hold dates or durations, which a literal cannot hold.

        Example: `{"first": timedelta(hours=1)}` -> {"first": "PT1H"}.
        """
        values: dict[Any, Json] = {}
        valid = True
        for key, element in zip(keys, elements, strict=True):
            if key is None:
                self.report(scope, element, Code.DEFAULT_NOT_LITERAL, "the default is written out, without **")
                valid = False
                continue
            value = self._default(scope, module, element, kind)
            valid = valid and value is not _MISSING
            try:
                # In a mapping of its own, so that a key Python cannot hash is refused as well.
                (name,) = _evaluate(ast.Dict([key], [ast.Constant(None)]))
            except ValueError:
                self.report(scope, key, Code.DEFAULT_NOT_LITERAL, "a key of the default is a literal")
                valid = False
                continue
            values[name] = value
        return values if valid else _MISSING

    def _built_default(self, scope: _Scope, default: ast.Call, expected: str) -> Json:
        """Build the date or duration that a default's call with literal arguments stands for, as its text."""
        try:
            args = [_evaluate(a) for a in default.args]
            # `**` has no name, which no call takes.
            keywords = {k.arg or "**": _evaluate(k.value) for k in default.keywords}
            if expected == "date":
                return datetime.date(*args, **keywords).isoformat()
            duration = datetime.timedelta(*args, **keywords)
        except (ValueError, TypeError, OverflowError) as error:
            # A timedelta overflows on a length beyond what Python holds, which is beyond the longest duration too.
            if expected == "date" or not isinstance(error, OverflowError):
                self.report(scope, default, Code.DEFAULT_NOT_LITERAL, "the default is built from literals")
                return _MISSING
            duration = None
        if duration is None or not datetime.timedelta(0) <= duration <= _LONGEST_DURATION:
            message = f"a duration is not negative and at most {_LONGEST_DURATION.days} days"
            self.report(scope, default, Code.DEFAULT_VIOLATES_CONSTRAINT, message)
            return _MISSING
        return _duration(duration)

    def _outputs(
        self, scope: _Scope, module: _Module, function: ast.FunctionDef, plan: _PlanRead
    ) -> tuple[dict[str, Output], dict[str, dict[str, Json]]]:
        """Read a node's return annotation into its output ports and value outputs.

        Example: `-> ArrowStream` -> ({"data": Output()}, {}); `-> None` -> ({}, {}).
        """
        if function.returns is None:
            self.report(scope, function, Code.ANNOTATION_MISSING, "a node's return type is annotated")
            return {}, {}
        kind = self.type_of(scope, module, function.returns)
        match kind:
            case None:
                return {}, {}
            case _NoneType():
                return {}, {}
            case _Table(kind=table):
                if not isinstance(plan, _UnreadPlan) and table not in _TABLES_OF_PLAN[plan]:
                    self.report(scope, function.returns, Code.OUTPUT_WRONG_TABLE_TYPE, _table_message(plan))
                return {"data": Output()}, {}
            case _Class(module=class_module, node=node):
                return self._output_class(scope, class_module, node, plan)
            case _:
                message = "a node returns one table, an output class or None"
                self.report(scope, function.returns, Code.OUTPUT_UNSUPPORTED, message)
                return {}, {}

    def _output_class(
        self, scope: _Scope, module: _Module, node: ast.ClassDef, plan: _PlanRead
    ) -> tuple[dict[str, Output], dict[str, dict[str, Json]]]:
        """Read the frozen dataclass a node returns into its output ports and value outputs.

        Example: fields `data: ibis.Table` and `removed: Value[int]` -> ({"data": Output()},
        {"removed": {"type": "integer"}}).
        """
        class_scope = _Scope(module, scope.node)
        if not any(self._is_frozen_dataclass(class_scope, module, d) for d in node.decorator_list):
            message = f"{node.name} is a dataclass declared with frozen=True"
            self.report(class_scope, node, Code.OUTPUT_CLASS_NOT_FROZEN_DATACLASS, message)
            return {}, {}
        outputs: dict[str, Output] = {}
        values: dict[str, dict[str, Json]] = {}
        for statement in node.body:
            if not isinstance(statement, ast.AnnAssign) or not isinstance(statement.target, ast.Name):
                continue
            name = statement.target.id
            field_scope = _Scope(module, scope.node, name)
            if not _is_identifier(name):
                self.report(field_scope, statement, Code.NAME_INVALID, f"{name} is not an identifier of the IR")
            if statement.value is not None:
                self.report(field_scope, statement.value, Code.OUTPUT_CLASS_FIELD_DEFAULT, "an output has no default")
                continue
            kind = self.type_of(field_scope, module, statement.annotation)
            match kind:
                case None:
                    continue
                case _Table(kind=table):
                    if not isinstance(plan, _UnreadPlan) and table not in _TABLES_OF_PLAN[plan]:
                        message = _table_message(plan)
                        self.report(field_scope, statement.annotation, Code.OUTPUT_WRONG_TABLE_TYPE, message)
                    outputs[name] = Output()
                case _Value(inner=inner):
                    markers: tuple[_Marker, ...] = ()
                    if isinstance(inner, _Annotated):
                        inner, markers = inner.inner, inner.markers
                    schema = self._schema(field_scope, statement.annotation, inner, nested=False)
                    if schema is None:
                        continue
                    for marker in markers:
                        if marker.kind not in _CONSTRAINTS:
                            message = f"{marker.kind} does not annotate a value output"
                            self.report(marker.scope, marker.node, Code.MARKER_NOT_ALLOWED, message)
                            schema = None
                            break
                    if schema is not None and self._apply_markers(inner, markers, schema, {}):
                        values[name] = schema
                case _:
                    message = "an output-class field is a table type or Value[...]"
                    self.report(field_scope, statement.annotation, Code.OUTPUT_CLASS_INVALID_FIELD, message)
        return outputs, values

    def _is_frozen_dataclass(self, scope: _Scope, module: _Module, decorator: ast.expr) -> bool:
        if not isinstance(decorator, ast.Call):
            return False
        mark = len(self.diagnostics)
        symbol = self.resolve(scope, module, decorator.func, ())
        if self._refused(mark):
            # It may be the dataclass decorator, and has been reported.
            return True
        if self.known(symbol) != "dataclass":
            return False
        frozen = [k for k in decorator.keywords if k.arg == "frozen"]
        return bool(frozen) and isinstance(frozen[0].value, ast.Constant) and frozen[0].value.value is True


_MISSING: Any = object()


def _diagnostic(scope: _Scope, at: ast.AST, code: Code, message: str) -> Diagnostic:
    line = getattr(at, "lineno", 1)
    column = getattr(at, "col_offset", 0) + 1
    return Diagnostic(scope.module.path, line, column, scope.node, scope.field, code, message)


_MARKER_TARGETS = {
    "Minimum": "an int or float parameter",
    "Maximum": "an int or float parameter",
    "Pattern": "a str parameter",
    "Title": "any parameter",
    "Column": "a str parameter",
    "ColumnSelector": "a Sequence[str] parameter",
    "Binding": "a str parameter",
    "Secret": "a SecretHandle parameter",
}
_ROLE_TARGETS = {
    "Grouping": "a Column or ColumnSelector parameter",
    "Order": "a Column or ColumnSelector parameter",
    "Seed": "an int parameter",
    "SideEffectTarget": "a Binding parameter",
}


def _marker_fits(marker: str, kind: _Type) -> bool:
    match marker:
        case "Minimum" | "Maximum":
            return kind in (_Primitive("int"), _Primitive("float"))
        case "Pattern" | "Column" | "Binding":
            return kind == _Primitive("str")
        case "Secret":
            return kind == _SecretHandle()
        case "ColumnSelector":
            return kind == _Sequence(_Primitive("str"))
        case _:
            return True


def _role_fits(role: str, kind: _Type, schema: dict[str, Json]) -> bool:
    match role:
        case "Grouping" | "Order":
            return schema.get("format") in ("column", "column_selector")
        case "Seed":
            return kind == _Primitive("int")
        case _:
            return schema.get("format") == "binding"


def _holds_table(kind: _Type) -> bool:
    match kind:
        case _Table():
            return True
        case _Optional(inner=inner) | _Sequence(item=inner):
            return _holds_table(inner)
        case _:
            return False


def _holds_time(kind: _Type) -> bool:
    """Say whether a type is or holds a date, a duration or a date-time, whose values are written as calls."""
    match kind:
        case _Primitive(kind=name):
            return name in ("date", "timedelta", "datetime")
        case _Annotated(inner=inner) | _Sequence(item=inner) | _Mapping(value=inner):
            return _holds_time(inner)
        case _:
            return False


def _table_message(plan: Plan | None) -> str:
    allowed = " or ".join(_TABLE_NAMES[k] for k in _TABLES_OF_PLAN[plan])
    return f"{_PLAN_NAMES[plan] if plan else 'eager code'} takes and returns {allowed}"


def _is_type_checking(test: ast.expr) -> bool:
    return (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or (
        isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
    )


def _recognized(name: str) -> bool:
    """Say whether a dotted name is a recognized module or lies within one.

    Example: "shadouf.sdk.nodes.node" -> True; "typing.Literal" -> True; "shadouf.nodes.common" -> False.
    """
    return any(name == module or name.startswith(f"{module}.") for module in _RECOGNIZED_MODULES)


def _holds_recognized(name: str) -> bool:
    """Say whether a recognized module lies within a dotted name that is not one itself.

    Example: "shadouf" -> True, since it holds shadouf.sdk; "pkg" -> False.
    """
    return any(module.startswith(f"{name}.") for module in _RECOGNIZED_MODULES)


def _is_identifier(name: str) -> bool:
    return bool(_IDENTIFIER.fullmatch(name)) and name not in _NOT_IDENTIFIERS


def _is_none(expression: ast.expr) -> bool:
    return isinstance(expression, ast.Constant) and expression.value is None


def _evaluate(expression: ast.expr) -> Any:
    """Return the value of a literal, or raise ValueError when the expression is no literal or has no value."""
    try:
        return ast.literal_eval(expression)
    except TypeError as error:
        # A mapping with a key, or a set with a member, that Python cannot hash, such as {[1]: 2}.
        raise ValueError(str(error)) from error


def _literal_or_none(expression: ast.expr) -> Any:
    try:
        return _evaluate(expression)
    except ValueError:
        return None


def _decorator_problem(argument: str, value: Any) -> str | None:
    match argument:
        case "version":
            ok = isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= _LARGEST_INTEGER
            return None if ok else f"version is an integer from 1 to {_LARGEST_INTEGER}"
        case "title":
            if not isinstance(value, str):
                return "title is a string"
            return None if _representable(value) else f"title is {_UNREPRESENTABLE}"
        case "tags":
            if not isinstance(value, list | tuple) or not all(isinstance(t, str) and _is_identifier(t) for t in value):
                return "tags is a list of identifiers"
            return None if len(set(value)) == len(value) else "tags are distinct"
        case "memory_overhead":
            ok = isinstance(value, str) and bool(_MEMORY_QUANTITY.fullmatch(value))
            return None if ok else 'memory_overhead is a quantity such as "1Gi"'
        case _:
            if not isinstance(value, list | tuple) or not all(isinstance(d, str) and _is_identifier(d) for d in value):
                return "dialects is a list of identifiers"
            return None if len(set(value)) == len(value) else "dialects are distinct"


def _docstring(text: str | None) -> tuple[str | None, dict[str, str]]:
    """Split a Google-style docstring into the description without its Args section and the arguments'."""
    if not text:
        return None, {}
    lines = text.splitlines()
    descriptions: dict[str, str] = {}
    kept: list[str] = []
    index = 0
    while index < len(lines):
        if lines[index].strip() in ("Args:", "Arguments:") and not lines[index].startswith(" "):
            index += 1
            current: str | None = None
            indent: int | None = None
            while index < len(lines) and (not lines[index].strip() or lines[index].startswith(" ")):
                line = lines[index]
                index += 1
                if not line.strip():
                    continue
                depth = len(line) - len(line.lstrip())
                indent = depth if indent is None else indent
                entry = re.match(r"^(\w+)\s*(?:\([^)]*\))?:\s*(.*)$", line.strip())
                if depth == indent and entry:
                    current = str(entry.group(1))
                    descriptions[current] = str(entry.group(2))
                elif current is not None:
                    descriptions[current] = f"{descriptions[current]} {line.strip()}".strip()
            continue
        kept.append(lines[index])
        index += 1
    description = "\n".join(kept).strip()
    return description or None, descriptions


def _duration(value: datetime.timedelta) -> str:
    """Write a duration in the one form that writers use, such as P7DT12H or PT0.00001S.

    The parts come from the whole numbers a timedelta holds: total_seconds() loses microseconds in long ones.
    """
    minutes, seconds = divmod(value.seconds, 60)
    hours, minutes = divmod(minutes, 60)
    fraction = f".{value.microseconds:06}".rstrip("0") if value.microseconds else ""
    clock = (f"{hours}H" if hours else "") + (f"{minutes}M" if minutes else "")
    clock += f"{seconds}{fraction}S" if seconds or fraction else ""
    text = (f"{value.days}D" if value.days else "") + (f"T{clock}" if clock else "")
    return f"P{text}" if text else "PT0S"


def _json(value: Any) -> Json:
    if isinstance(value, tuple):
        return [_json(v) for v in value]
    if isinstance(value, list):
        return [_json(v) for v in value]
    if isinstance(value, dict):
        return {k: _json(v) for k, v in value.items()}
    return value


_UNREPRESENTABLE = (
    f"a value the IR cannot hold: integers lie within ±{_LARGEST_INTEGER}, other numbers are finite, and strings hold "
    "no surrogates and no noncharacters"
)
# U+FFFE and U+FFFF, and the last two characters of each plane above, are the other noncharacters.
_FORBIDDEN_CHARACTERS = re.compile("[\ud800-\udfff\ufdd0-\ufdef]")


def _representable(value: Json) -> bool:
    """Say whether the YAML subset can hold every number and string in a value (docs/ir/02-yaml-subset.md)."""
    match value:
        case str():
            return not _FORBIDDEN_CHARACTERS.search(value) and all(ord(c) & 0xFFFE != 0xFFFE for c in value)
        case int():
            return abs(value) <= _LARGEST_INTEGER
        case float():
            return math.isfinite(value)
        case list():
            return all(map(_representable, value))
        case dict():
            return all(map(_representable, (*value, *value.values())))
        case _:
            return True


def _shown(value: Json) -> str:
    """Return a value as a message shows it."""
    try:
        return repr(value)
    except ValueError:
        # Python refuses to write an integer of over 4,300 digits.
        return "the value"


def _violation(value: Json, schema: dict[str, Json]) -> str | None:
    """State how a default breaks a parameter schema: starting with "is not" for a wrong type."""
    kind = schema["type"]
    checks = {
        "string": isinstance(value, str),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, int | float) and not isinstance(value, bool),
        "boolean": isinstance(value, bool),
        "array": isinstance(value, list),
        "object": isinstance(value, dict) and all(isinstance(k, str) for k in value),
    }
    if not checks[kind]:
        return f"is not of type {kind}"
    if "enum" in schema and value not in schema["enum"]:
        return f"{_shown(value)} is not one of {schema['enum']}"
    if "minimum" in schema and value < schema["minimum"]:
        return f"{_shown(value)} is below the minimum {schema['minimum']}"
    if "maximum" in schema and value > schema["maximum"]:
        return f"{_shown(value)} is above the maximum {schema['maximum']}"
    if "pattern" in schema and isinstance(value, str) and not re.search(schema["pattern"], value):
        return f"{value!r} does not match the pattern {schema['pattern']}"
    members: list[Json] = []
    member_schema: dict[str, Json] = {}
    if isinstance(value, list):
        # Only a column selector states no items: they are always strings.
        members, member_schema = list(value), schema.get("items", _PRIMITIVES["str"])
    elif isinstance(value, dict):
        members, member_schema = list(value.values()), schema["additionalProperties"]
    for member in members:
        problem = _violation(member, member_schema)
        if problem is not None:
            return problem
    return None
