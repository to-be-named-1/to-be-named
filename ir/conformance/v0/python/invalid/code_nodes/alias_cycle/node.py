from collections.abc import Sequence

from sdk.nodes import node

type Tree = Sequence[Tree]


@node()
def grow(*, tree: Tree) -> None: ...
