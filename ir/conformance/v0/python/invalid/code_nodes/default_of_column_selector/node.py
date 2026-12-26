from collections.abc import Sequence
from typing import Annotated

from shadouf.sdk.nodes import ArrowStream, ColumnSelector, node


@node()
def selectors(
    data: ArrowStream,
    *,
    numbers: Annotated[Sequence[str], ColumnSelector(of="data")] = [1, 2],
    mixed: Annotated[Sequence[str], ColumnSelector(of="data")] = ["a", None],
    text: Annotated[Sequence[str], ColumnSelector(of="data")] = "a",
) -> None: ...
