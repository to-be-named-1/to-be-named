# Integers beyond 2^53-1 on either side of zero, and numbers that overflow to infinity.
from collections.abc import Mapping, Sequence
from typing import Annotated, Literal

from shadouf.sdk.nodes import ArrowStream, Maximum, Minimum, node


@node()
def members(*, level: Literal[1, 9007199254740992, -9007199254740992]) -> None: ...


@node()
def markers(
    *,
    low: Annotated[int, Minimum(-9007199254740992)],
    high: Annotated[int, Maximum(9007199254740992)],
    infinite: Annotated[float, Maximum(1e400)],
) -> None: ...


@node()
def defaults(
    data: ArrowStream,
    *,
    integer: int = 9007199254740992,
    whole: float = -9007199254740992,
    infinite: float = 1e400,
    listed: Sequence[int] = [1, 9007199254740992],
    mapped: Mapping[str, float] = {"a": 1.5, "b": -1e400},
    nested: Sequence[Mapping[str, int]] = [{"a": 1}, {"b": 9007199254740992}],
) -> None: ...


@node()
def mistyped(*, label: str = 9007199254740992) -> None: ...
