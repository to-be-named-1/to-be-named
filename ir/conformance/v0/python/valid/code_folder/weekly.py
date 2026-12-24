# A bare import of sdk.nodes reaches everything through its full name, the enums included.
import sdk.nodes
from common import Unit


@sdk.nodes.node(version=1, gpu=sdk.nodes.Gpu.SUPPORTED, memory_class=sdk.nodes.MemoryClass.NON_SPILLING)
def weekly(data: sdk.nodes.ArrowStream, *, unit: Unit = "week") -> sdk.nodes.ArrowStream:
    return data
