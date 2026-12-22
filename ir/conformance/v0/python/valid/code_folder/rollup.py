from common import Unit
from sdk import nodes
from sdk.nodes import ArrowStream, node


@node(version=1, memory_class=nodes.MemoryClass.NON_SPILLING)
def rollup(data: ArrowStream, *, unit: Unit = "day") -> ArrowStream:
    return data
