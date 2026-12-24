try:
    from sdk.nodes import *
except ImportError:
    pass


@node()
def starred() -> None: ...
