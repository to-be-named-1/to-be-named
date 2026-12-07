from pkg import common
from sdk.nodes import node


@node(version=1, memory_class="streaming")
def from_package(*, mode: common.Mode = "a") -> None:
    """Pick a mode."""
