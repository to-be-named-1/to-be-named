from typing import Literal

from shadouf.sdk.nodes import node

FAST = "fast"


@node()
def pick(
    *,
    named: Literal["full", FAST],
    boolean: Literal[True],
    fraction: Literal[1.5],
    nothing: Literal[None],
    mixed: Literal[1, True],
) -> None: ...
