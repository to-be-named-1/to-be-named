"""The names node code is written with: the node decorator, its enums, the markers, Value, ArrowStream and
SecretHandle.

The decorator, its enums and the markers do nothing when the code runs. Readers find their meaning in the source
text, without executing it.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Never

from shadouf.ir.reader import Gpu, MemoryClass, Plan
from shadouf.sdk.formats import ArrowStream

if TYPE_CHECKING:
    import ibis
    import polars

__all__ = [
    "ArrowStream",
    "Binding",
    "Column",
    "ColumnSelector",
    "Gpu",
    "Grouping",
    "Maximum",
    "MemoryClass",
    "Minimum",
    "Order",
    "Pattern",
    "Plan",
    "Secret",
    "SecretHandle",
    "Seed",
    "SideEffectTarget",
    "Title",
    "Value",
    "node",
]

# ibis.Value rather than ibis.Scalar: Ibis declares operations on scalars, such as subtracting two counts, as
# returning types like NumericValue that cover columns too. Derivation checks that a plan's value is a scalar.
type Value[T] = T | ibis.Value | polars.Expr
"""A value output of an output class: the value itself in eager code, or an expression over the plan in a plan."""


def node[F: Callable[..., object]](
    *,
    plan: Plan | None = None,
    version: int | None = None,
    title: str | None = None,
    tags: Sequence[str] | None = None,
    gpu: Gpu | None = None,
    memory_class: MemoryClass | None = None,
    memory_overhead: str | None = None,
    dialects: Sequence[str] | None = None,
) -> Callable[[F], F]:
    """Mark a module-level function as a node.

    Every argument must be a literal, or for plan, gpu and memory_class a member of their enum, such as
    MemoryClass.SPILLING; a string is refused. The function is returned unchanged.

    Args:
        plan: Plan.IBIS or Plan.POLARS for a function that returns a plan; None for eager code.
        version: The node type's version, required for a published node type.
        title: The node type's title.
        tags: Identifiers under which the palette groups and finds the node type.
        gpu: Whether the node can or must use a GPU.
        memory_class: The node's memory class, as its author tested it, required for a published node type. A code
            node's memory class is MemoryClass.NON_SPILLING.
        memory_overhead: Memory the node holds outside any engine regardless of its data, such as "1Gi", which the
            unit's request adds to the engines' limits.
        dialects: The warehouse dialects an Ibis plan supports.
    """

    def mark(function: F) -> F:
        return function

    return mark


@dataclass(frozen=True)
class Minimum:
    """The smallest value an integer or number parameter accepts."""

    value: int | float


@dataclass(frozen=True)
class Maximum:
    """The largest value an integer or number parameter accepts."""

    value: int | float


@dataclass(frozen=True)
class Pattern:
    """A regular expression that a string parameter's value must match."""

    regex: str


@dataclass(frozen=True)
class Title:
    """The title of a parameter."""

    text: str


@dataclass(frozen=True, kw_only=True)
class Column:
    """A string parameter naming one column of the input named by `of`."""

    of: str


@dataclass(frozen=True, kw_only=True)
class ColumnSelector:
    """A sequence parameter selecting columns of the input named by `of`; the code receives the names selected."""

    of: str


@dataclass(frozen=True)
class Binding:
    """A string parameter holding a logical name, bound to a resource per environment."""


@dataclass(frozen=True)
class Secret:
    """Marks a SecretHandle parameter: a secret that the node's computation uses, such as the key of a keyed hash.

    The parameter holds the secret's logical name, bound per environment. A node reading one is never served from
    cache. Credentials for storage and services reach connectors, never node code.
    """


class SecretHandle:
    """What node code receives for a secret parameter: a handle on the secret, never its text.

    It holds the secret's logical name, never its value, and has no text form: str() and formatting raise, and repr
    shows neither the name nor the value. A plan uses the handle itself, and the runtime binds the secret
    when the plan runs; eager code calls value() where it runs.
    """

    __slots__ = ("_name",)

    def __init__(self, name: str) -> None:
        self._name = name

    def __repr__(self) -> str:
        return "SecretHandle(<hidden>)"

    def __str__(self) -> Never:
        raise TypeError("a secret has no text form; call value() where the node runs")

    def __format__(self, format_spec: str) -> Never:
        raise TypeError("a secret has no text form; call value() where the node runs")

    def value(self) -> str:
        """Return the secret's current value.

        Raises:
            RuntimeError: No secret provider is bound, as at derivation and outside an execution unit.
        """
        raise RuntimeError("no secret provider is bound: a secret's value is read only in an execution unit")


@dataclass(frozen=True)
class Grouping:
    """Marks the column or column-selector parameter that supplies the node's grouping key."""


@dataclass(frozen=True)
class Order:
    """Marks the column or column-selector parameter that supplies the sort key the result depends on."""


@dataclass(frozen=True)
class Seed:
    """Marks the integer parameter that seeds the node's randomness."""


@dataclass(frozen=True)
class SideEffectTarget:
    """Marks the binding parameter naming the external target of the node's side effect."""
