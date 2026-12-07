import pkg.common
from sdk.nodes import node


@node(version=1, memory_class="streaming")
def dotted(*, mode: pkg.common.Mode = "a") -> None:
    """Pick a mode."""
