from collections.abc import Sequence

from shadouf.sdk.nodes import ArrowStream, MemoryClass, node


@node(version=1, memory_class=MemoryClass.FIXED)
def combine(
    main: ArrowStream,
    parts: Sequence[ArrowStream],
    extra: ArrowStream | None = None,
    more: Sequence[ArrowStream] = [],
) -> ArrowStream:
    """Combine several inputs into one table."""
    return main
