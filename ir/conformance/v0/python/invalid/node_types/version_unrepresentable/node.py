from shadouf.sdk.nodes import MemoryClass, node


@node(version=9007199254740992, memory_class=MemoryClass.FIXED)
def late() -> None: ...
