import helpers
from sdk.nodes import ArrowStream, node


@helpers.cache
@node()
def cached(data: ArrowStream) -> None: ...
