from collections.abc import Mapping, Sequence
from typing import Annotated, Literal

from shadouf.sdk.nodes import Maximum, Minimum, Pattern, node


@node()
def constrained(
    *,
    mode: Literal["fast", "full"] = "slow",
    most: Annotated[int, Maximum(10)] = 11,
    least: Annotated[float, Minimum(0.5)] = 0.4,
    prefix: Annotated[str, Pattern("^[a-z]+$")] = "A1",
    listed: Sequence[Annotated[int, Maximum(10)]] = [1, 11],
    mapped: Mapping[str, Annotated[int, Minimum(1)]] = {"a": 1, "b": 0},
    nested: Sequence[Mapping[str, Literal[1, 2]]] = [{"a": 1}, {"a": 3}],
) -> None: ...


@node()
def typed(
    *,
    whole: int = 1.0,
    boolean: int = True,
    fraction: float = False,
    flag: bool = 1,
    text: str = None,
    items: Sequence[int] = 1,
    pairs: Mapping[str, int] = [],
    keys: Mapping[str, int] = {1: 1},
    member: Sequence[int] = [1, "two"],
) -> None: ...
