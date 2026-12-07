from common import Unit
from sdk.nodes import ArrowStream, node


@node(version=1, memory_class="blocking_non_spilling")
def rollup(data: ArrowStream, *, unit: Unit = "day") -> ArrowStream:
    return data
