"""Names bound under a condition that no decorator, annotation or default uses, and what only looks like one."""

import sys
from datetime import date
from typing import TYPE_CHECKING

import ibis
from shadouf.sdk.nodes import ArrowStream, MemoryClass, Plan, node

try:
    import orjson
except ImportError as error:
    orjson = None

try:
    from numba import njit as fast
except ImportError:
    fast = None

try:
    from ...elsewhere import helper
except ImportError:
    helper = None

if TYPE_CHECKING:
    from datetime import timedelta
else:
    timedelta = None

if any(date for date in sys.argv) or (lambda ArrowStream: (node := ArrowStream))(None):
    lengths = {MemoryClass: 1 for MemoryClass in ()}

if sys.platform == "win32":

    def local() -> None:
        import datetime as date

ibis.options.interactive = True


@fast
def helper_of_a_node(value: orjson.Fragment) -> None: ...


@node(version=1, memory_class=MemoryClass.FIXED)
def since(data: ArrowStream, *, day: date, length: timedelta) -> None: ...


@node(version=1, memory_class=MemoryClass.FIXED, plan=Plan.IBIS)
def pick(data: ibis.Table) -> ibis.Table: ...
