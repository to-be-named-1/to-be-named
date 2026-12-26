from collections.abc import Sequence
from typing import Annotated

from shadouf.sdk.nodes import ArrowStream, Title, node


def make() -> list[ArrowStream]:
    return []


@node()
def names(Data: ArrowStream, loop: ArrowStream) -> None: ...


@node()
def untyped(data) -> None: ...


@node()
def defaults(
    required: ArrowStream = None,
    optional: ArrowStream | None = 3,
    computed: ArrowStream | None = make(),
    many: Sequence[ArrowStream] = None,
    made: Sequence[ArrowStream] = make(),
) -> None: ...


@node()
def marked(data: Annotated[ArrowStream, Title("Rows")]) -> None: ...


@node()
def nested(tables: Sequence[Sequence[ArrowStream]], several: Sequence[ArrowStream] | None = None) -> None: ...


@node()
def expanded(**tables: ArrowStream) -> None: ...
