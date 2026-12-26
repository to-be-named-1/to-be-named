from shadouf.sdk.nodes import ArrowStream, node


@node(version=1, title="Roll up")
def rollup(data: ArrowStream) -> ArrowStream:
    return data


@node(version=1, memory_class=None)
def unstated(data: ArrowStream) -> ArrowStream:
    return data
