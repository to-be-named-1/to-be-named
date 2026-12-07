from sdk.nodes import ArrowStream, node


@node(title="Roll up", memory_class="blocking_non_spilling")
def rollup(data: ArrowStream) -> ArrowStream:
    return data
