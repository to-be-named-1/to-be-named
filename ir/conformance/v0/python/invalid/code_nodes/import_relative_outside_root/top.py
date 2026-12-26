# A module at the root belongs to no package, so one dot already climbs past the root.
from . import helpers
from shadouf.sdk.nodes import node


@node()
def top() -> None: ...
