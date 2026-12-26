# Defaults that lie exactly on a bound, and defaults written as tuples.
from collections.abc import Sequence
from datetime import timedelta
from typing import Annotated

from shadouf.sdk.nodes import ArrowStream, Maximum, MemoryClass, Minimum, node


@node(version=1, memory_class=MemoryClass.FIXED, tags=("joins", "tested"))
def bounds(
    many: Sequence[ArrowStream] = (),
    *,
    least: Annotated[int, Minimum(1), Maximum(10)] = 1,
    most: Annotated[int, Minimum(1), Maximum(10)] = 10,
    pairs: Sequence[Sequence[int]] = ((1, 2), (3,)),
    never: timedelta = timedelta(),
    clock: timedelta = timedelta(hours=1, minutes=2, seconds=3.5),
) -> None: ...
