# The largest numbers the YAML subset holds. A float is not held to the range of integers.
from collections.abc import Mapping, Sequence
from typing import Annotated, Literal

from shadouf.sdk.nodes import Maximum, MemoryClass, Minimum, node


@node(version=9007199254740991, memory_class=MemoryClass.FIXED)
def largest(
    *,
    level: Literal[-9007199254740991, 9007199254740991] = 9007199254740991,
    bounded: Annotated[int, Minimum(-9007199254740991), Maximum(9007199254740991)] = -9007199254740991,
    ratio: float = 1.5e300,
    listed: Sequence[int] = [9007199254740991],
    mapped: Mapping[str, float] = {"a": 9007199254740992.0},
) -> None: ...
