# From a package, a second dot climbs past the root.
from .. import helpers
from shadouf.sdk.nodes import node


@node()
def climbs() -> None: ...
