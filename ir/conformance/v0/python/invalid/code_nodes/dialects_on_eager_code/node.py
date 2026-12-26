from shadouf.sdk.nodes import ArrowStream, node


@node(dialects=["snowflake"])
def absent(data: ArrowStream) -> None: ...


@node(plan=None, dialects=["snowflake"])
def none(data: ArrowStream) -> None: ...
