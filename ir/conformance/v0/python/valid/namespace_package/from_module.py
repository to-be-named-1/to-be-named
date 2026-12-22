from pkg.common import Mode
from sdk.nodes import MemoryClass, node


@node(version=1, memory_class=MemoryClass.FIXED)
def from_module(*, mode: Mode = "a") -> None:
    """Pick a mode."""
