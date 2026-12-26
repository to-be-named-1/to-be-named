from shadouf.sdk.nodes import MemoryClass, node


@node(version=0, memory_class=MemoryClass.FIXED)
def zero() -> None: ...


@node(version=True, memory_class=MemoryClass.FIXED)
def boolean() -> None: ...


@node(version=1.0, memory_class=MemoryClass.FIXED)
def fraction() -> None: ...


@node(version="1", memory_class=MemoryClass.FIXED)
def text() -> None: ...
