from pkg import common
from shadouf.sdk.nodes import MemoryClass, node


@node(version=1, memory_class=MemoryClass.FIXED)
def from_package(*, mode: common.Mode = "a") -> None:
    """Pick a mode."""
