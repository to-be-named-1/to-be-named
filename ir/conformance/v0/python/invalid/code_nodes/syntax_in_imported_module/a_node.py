import helpers
from shadouf.sdk.nodes import ArrowStream, node


@helpers.cache
@node()
def cached(data: ArrowStream) -> None: ...
