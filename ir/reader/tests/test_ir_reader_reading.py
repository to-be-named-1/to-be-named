from dataclasses import fields
from pathlib import Path
from typing import Any

import pytest
import yaml

from ir.reader import (
    DOCUMENT_FIELDS,
    Code,
    CodeNodeContract,
    ContractError,
    Diagnostic,
    Kind,
    MemoryClass,
    NodeTypeContract,
    read,
)

CORPUS = Path(__file__).parents[2] / "conformance/v0/python"
VALID = sorted(path for path in (CORPUS / "valid").iterdir() if path.is_dir())
INVALID: list[tuple[Kind, Path]] = [
    *(("code_node", path) for path in sorted((CORPUS / "invalid" / "code_nodes").iterdir())),
    *(("node_type", path) for path in sorted((CORPUS / "invalid" / "node_types").iterdir())),
]


def load(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def expected_documents(case: Path) -> dict[str, Any]:
    return {path.stem: load(path) for path in (case / "expected").glob("*.yaml")}


@pytest.mark.parametrize("case", VALID, ids=lambda path: path.name)
def test_reads_valid_case_as_node_types_into_expected_documents(case: Path) -> None:
    reading = read(case, kind="node_type")

    assert reading.diagnostics == ()
    documents = {contract.function: contract.document(image="platform-base") for contract in reading.contracts}
    assert documents == expected_documents(case)


@pytest.mark.parametrize("case", VALID, ids=lambda path: path.name)
def test_reads_valid_case_as_code_nodes_without_what_only_node_types_state(case: Path) -> None:
    reading = read(case, kind="code_node")

    assert reading.diagnostics == ()
    left_out = {*DOCUMENT_FIELDS, *(f.name for f in NodeTypeContract.own_fields())}
    expected = {
        name: {key: value for key, value in document.items() if key not in left_out}
        for name, document in expected_documents(case).items()
    }
    assert {contract.function: contract.mapping() for contract in reading.contracts} == expected
    assert all(type(contract) is CodeNodeContract for contract in reading.contracts)


@pytest.mark.parametrize(("kind", "case"), INVALID, ids=lambda value: value.name if isinstance(value, Path) else value)
def test_reports_invalid_case_errors_by_code_and_location(kind: Kind, case: Path) -> None:
    reading = read(case, kind=kind)

    assert [entry(d) for d in reading.diagnostics] == load(case / "errors.yaml")


def entry(diagnostic: Diagnostic) -> dict[str, object]:
    # Parsers place syntax errors differently, so the corpus gives them by code and file only.
    if diagnostic.code == "syntax.invalid":
        return {"code": diagnostic.code, "path": diagnostic.path.as_posix()}
    return {
        "code": diagnostic.code,
        "path": diagnostic.path.as_posix(),
        "line": diagnostic.line,
        "column": diagnostic.column,
        "node": diagnostic.node,
        "field": diagnostic.field,
    }


def test_checked_raises_with_every_error() -> None:
    reading = read(CORPUS / "invalid" / "code_nodes" / "role_duplicate", kind="code_node")

    with pytest.raises(ContractError) as raised:
        reading.checked()

    assert raised.value.diagnostics == reading.diagnostics
    assert "seeds.second" in str(raised.value)


def test_checked_returns_contracts_when_valid() -> None:
    contracts = read(CORPUS / "valid" / "filter", kind="node_type").checked()

    assert [(contract.name, contract.version) for contract in contracts] == [("filter", 1)]


def test_names_arrow_stream_when_eager_code_takes_a_library_table(tmp_path: Path) -> None:
    (tmp_path / "node.py").write_text(
        "import pandas as pd\nfrom sdk.nodes import ArrowStream, node\n\n\n"
        "@node()\ndef pick(data: pd.DataFrame) -> ArrowStream: ...\n"
    )

    (diagnostic,) = read(tmp_path, kind="code_node").diagnostics

    assert diagnostic.code == Code.INPUT_WRONG_TABLE_TYPE
    assert "sdk.nodes.ArrowStream" in diagnostic.message


def test_reads_no_memory_class_for_a_code_node(tmp_path: Path) -> None:
    (tmp_path / "node.py").write_text(
        "from sdk.nodes import MemoryClass, node\n\n\n@node(memory_class=MemoryClass.FIXED)\ndef pick() -> None: ...\n"
    )

    (contract,) = read(tmp_path, kind="code_node").checked()

    assert "memory_class" not in contract.mapping()


def test_reads_a_memory_class_as_its_enum_member(tmp_path: Path) -> None:
    (tmp_path / "node.py").write_text(
        "from sdk.nodes import MemoryClass, node\n\n\n@node(version=1, memory_class=MemoryClass.SPILLING)\n"
        "def pick() -> None: ...\n"
    )

    (contract,) = read(tmp_path, kind="node_type").checked()

    assert contract.memory_class is MemoryClass.SPILLING


def test_names_the_enum_members_when_a_string_is_written(tmp_path: Path) -> None:
    (tmp_path / "node.py").write_text('from sdk.nodes import node\n\n\n@node(plan="ibis")\ndef pick() -> None: ...\n')

    (diagnostic,) = read(tmp_path, kind="code_node").diagnostics

    assert diagnostic.code == Code.DECORATOR_INVALID_VALUE
    assert diagnostic.message == "plan is Plan.IBIS or Plan.POLARS"


def test_only_node_types_hold_what_only_node_types_state() -> None:
    own = {f.name for f in NodeTypeContract.own_fields()}

    assert own
    assert own.isdisjoint(f.name for f in fields(CodeNodeContract))


def test_reads_only_the_paths_given(tmp_path: Path) -> None:
    (tmp_path / "first.py").write_text("from sdk.nodes import node\n\n\n@node()\ndef first() -> None: ...\n")
    (tmp_path / "second.py").write_text("def broken(:\n")

    reading = read(tmp_path, [tmp_path / "first.py"], kind="code_node")

    assert [contract.name for contract in reading.contracts] == ["first"]
    assert reading.diagnostics == ()


def test_rejects_a_path_outside_the_root(tmp_path: Path) -> None:
    (tmp_path / "root").mkdir()
    (tmp_path / "elsewhere.py").write_text("from sdk.nodes import node\n\n\n@node()\ndef away() -> None: ...\n")

    with pytest.raises(ValueError, match="is not under the root"):
        read(tmp_path / "root", [tmp_path / "elsewhere.py"], kind="code_node")


def test_gives_no_contracts_from_a_file_with_errors_of_its_own(tmp_path: Path) -> None:
    (tmp_path / "clean.py").write_text("from sdk.nodes import node\n\n\n@node()\ndef clean() -> None: ...\n")
    (tmp_path / "starred.py").write_text(
        "from sdk.nodes import node\nfrom string import *\n\n\n@node()\ndef starred() -> None: ...\n"
    )

    reading = read(tmp_path, kind="code_node")

    assert [contract.name for contract in reading.contracts] == ["clean"]
    assert [(d.path.as_posix(), d.code) for d in reading.diagnostics] == [("starred.py", "import.star")]


def test_reports_a_node_nested_too_deeply_and_reads_the_others(tmp_path: Path) -> None:
    union = " | ".join(["int"] * 3000)
    (tmp_path / "deep.py").write_text(
        "from sdk.nodes import node\n\n\n"
        f"@node()\ndef deep(*, value: {union}) -> None: ...\n\n\n"
        "@node()\ndef shallow() -> None: ...\n"
    )

    reading = read(tmp_path, kind="code_node")

    assert [contract.name for contract in reading.contracts] == ["shallow"]
    assert [(d.code, d.line, d.node) for d in reading.diagnostics] == [("limit.nesting", 5, "deep")]


def test_reports_a_file_nested_too_deeply_to_parse(tmp_path: Path) -> None:
    (tmp_path / "deep.py").write_text("value = " + "-" * 100_000 + "1\n")

    reading = read(tmp_path, kind="code_node")

    (diagnostic,) = reading.diagnostics
    assert (diagnostic.path.as_posix(), diagnostic.code) == ("deep.py", Code.LIMIT_NESTING)
    assert (diagnostic.line, diagnostic.column) == (1, 1)


@pytest.mark.parametrize(
    ("source", "place"),
    [(b"first = 1\nsecond = )\n", (2, 10)), (b"first = 1\nsecond = '\0'\n", (1, 1))],
    ids=["placed by the parser", "not placed by the parser"],
)
def test_places_a_syntax_error(tmp_path: Path, source: bytes, place: tuple[int, int]) -> None:
    (tmp_path / "broken.py").write_bytes(source)

    (diagnostic,) = read(tmp_path, kind="code_node").diagnostics

    assert diagnostic.code == Code.SYNTAX_INVALID
    assert (diagnostic.line, diagnostic.column) == place


@pytest.mark.parametrize(
    ("annotation", "hint"), [("list[str]", "use Sequence or Mapping"), ("type[str]", "it is not recognized")]
)
def test_names_the_read_only_type_when_a_mutable_one_is_written(tmp_path: Path, annotation: str, hint: str) -> None:
    (tmp_path / "node.py").write_text(
        f"from sdk.nodes import node\n\n\n@node()\ndef pick(*, names: {annotation}) -> None: ...\n"
    )

    (diagnostic,) = read(tmp_path, kind="code_node").diagnostics

    assert diagnostic.code == Code.ANNOTATION_UNSUPPORTED
    assert hint in diagnostic.message


def test_every_code_the_corpus_expects_is_a_code_of_the_reader() -> None:
    expected = {entry["code"] for path in (CORPUS / "invalid").rglob("errors.yaml") for entry in load(path)}

    assert expected <= {code.value for code in Code}


def test_rejects_a_relative_import_in_the_roots_own_init(tmp_path: Path) -> None:
    (tmp_path / "__init__.py").write_text("from . import helpers\n")

    reading = read(tmp_path, kind="code_node")

    assert [(d.path.as_posix(), d.code) for d in reading.diagnostics] == [("__init__.py", Code.IMPORT_OUTSIDE_ROOT)]


def test_finds_a_module_in_the_order_python_looks_for_it(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg.py").write_text('from typing import Literal\n\ntype Mode = Literal["module"]\n')
    (tmp_path / "pkg" / "__init__.py").write_text('from typing import Literal\n\ntype Mode = Literal["package"]\n')
    (tmp_path / "node.py").write_text(
        "from pkg import Mode\nfrom sdk.nodes import node\n\n\n"
        '@node()\ndef pick(*, mode: Mode = "package") -> None: ...\n'
    )

    (contract,) = read(tmp_path, [tmp_path / "node.py"], kind="code_node").checked()

    assert contract.params["mode"]["enum"] == ["package"]
