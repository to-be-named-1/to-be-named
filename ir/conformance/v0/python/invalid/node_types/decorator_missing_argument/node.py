from shadouf.sdk.nodes import ArrowStream, MemoryClass, node


@node(title="Roll up", memory_class=MemoryClass.NON_SPILLING)
def rollup(data: ArrowStream) -> ArrowStream:
    return data
