from collections.abc import Sequence

from sdk.nodes import ArrowStream, node


@node()
def names(*, Limit: int, loop: int) -> None: ...


@node()
def tables(
    *,
    one: ArrowStream,
    optional: ArrowStream | None = None,
    many: Sequence[ArrowStream] = [],
) -> None: ...
