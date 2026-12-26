try:
    from shadouf.sdk.nodes import *
except ImportError:
    pass


@node()
def starred() -> None: ...
