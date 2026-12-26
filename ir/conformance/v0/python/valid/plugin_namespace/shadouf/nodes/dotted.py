import shadouf.nodes.common
from shadouf.sdk.nodes import MemoryClass, node


@node(version=1, memory_class=MemoryClass.FIXED)
def dotted(*, mode: shadouf.nodes.common.Mode = "a") -> None:
    """Pick a mode."""
