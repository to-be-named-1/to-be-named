# A bare import of shadouf.sdk.nodes reaches everything through its full name, the enums included.
import shadouf.sdk.nodes
from common import Unit


@shadouf.sdk.nodes.node(version=1, gpu=shadouf.sdk.nodes.Gpu.SUPPORTED, memory_class=shadouf.sdk.nodes.MemoryClass.NON_SPILLING)
def weekly(data: shadouf.sdk.nodes.ArrowStream, *, unit: Unit = "week") -> shadouf.sdk.nodes.ArrowStream:
    return data
