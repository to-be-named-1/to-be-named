from typing import Literal

from shadouf.sdk.nodes import node


@node()
def words(*, mode: Literal["fast", "full", "full"] = "fast") -> None: ...


@node()
def numbers(*, level: Literal[1, 2, 1, 2]) -> None: ...
