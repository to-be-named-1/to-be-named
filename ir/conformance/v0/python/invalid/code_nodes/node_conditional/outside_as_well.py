import sys

from shadouf.sdk.nodes import node

if sys.platform == "win32":
    from functools import cache as node


@node()
def outside_as_well() -> None: ...
