from sdk.nodes import ArrowStream, node


@node(version=1, title="Roll up")
def rollup(data: ArrowStream) -> ArrowStream:
    return data
