from shadouf.sdk.nodes import MemoryClass, node

from .common import Mode


@node(version=1, memory_class=MemoryClass.FIXED)
def relative(*, mode: Mode = "a") -> None:
    """Pick a mode."""
