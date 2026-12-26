import shadouf.sdk.nodes
from shadouf.nodes.common import Mode


@shadouf.sdk.nodes.node(version=1, memory_class=shadouf.sdk.nodes.MemoryClass.FIXED)
def bare_sdk(*, mode: Mode = "a") -> None:
    """Pick a mode."""
