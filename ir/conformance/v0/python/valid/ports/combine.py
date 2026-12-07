from collections.abc import Sequence

from sdk.nodes import ArrowStream, node


@node(version=1, memory_class="streaming")
def combine(
    main: ArrowStream,
    parts: Sequence[ArrowStream],
    extra: ArrowStream | None = None,
    more: Sequence[ArrowStream] = [],
) -> ArrowStream:
    """Combine several inputs into one table."""
    return main
