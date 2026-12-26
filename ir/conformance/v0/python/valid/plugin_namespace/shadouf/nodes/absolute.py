from shadouf.nodes.common import Mode
from shadouf.sdk.nodes import MemoryClass, node


@node(version=1, memory_class=MemoryClass.FIXED)
def absolute(*, mode: Mode = "a") -> None:
    """Pick a mode."""
