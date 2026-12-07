from pkg.common import Mode
from sdk.nodes import node


@node(version=1, memory_class="streaming")
def from_module(*, mode: Mode = "a") -> None:
    """Pick a mode."""
