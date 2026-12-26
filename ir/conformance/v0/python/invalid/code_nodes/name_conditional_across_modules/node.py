import common
from common import Day, Mode
from shadouf.sdk.nodes import node

try:
    import common as optional
except ImportError:
    optional = None


@node()
def names(*, mode: Mode, dotted: common.Mode, day: Day, module: optional.Day) -> None: ...
