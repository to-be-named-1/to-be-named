import sys

if sys.version_info >= (3, 14):
    from shadouf.sdk.nodes import node
else:
    node = None


@node()
def in_an_if() -> None: ...
