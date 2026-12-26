import pkg.common
from shadouf.sdk.nodes import MemoryClass, node


@node(version=1, memory_class=MemoryClass.FIXED)
def dotted(*, mode: pkg.common.Mode = "a") -> None:
    """Pick a mode."""
