# A memory class is a member of MemoryClass, not the string that the IR writes for it.
from shadouf.sdk.nodes import ArrowStream, node


@node(version=1, memory_class="spilling")
def rollup(data: ArrowStream) -> ArrowStream:
    return data
