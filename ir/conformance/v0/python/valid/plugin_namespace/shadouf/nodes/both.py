import shadouf.nodes.common
import shadouf.sdk.nodes


@shadouf.sdk.nodes.node(version=1, memory_class=shadouf.sdk.nodes.MemoryClass.FIXED)
def both(*, mode: shadouf.nodes.common.Mode = "a") -> None:
    """Pick a mode."""
