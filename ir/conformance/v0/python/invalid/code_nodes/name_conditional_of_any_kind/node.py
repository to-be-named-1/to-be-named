"""One error for a name bound under a condition, whatever it is bound to and wherever a decorator, an annotation or a
default uses it, also when its import cannot work."""

import sys
from datetime import timedelta

from shadouf.sdk.nodes import ArrowStream, node

if sys.platform == "win32":
    from datetime import date as Day
    from functools import total_ordering

    import ibis

    from ...outside import Mode as Outside


@node(plan=ibis.Table)
def argument() -> None: ...


@node()
def defaulted(*, length: timedelta = Day(2026, 1, 1)) -> None: ...


@total_ordering(frozen=True)
class Result:
    data: ArrowStream


@node()
def returned() -> Result: ...


@node()
def outside(*, mode: Outside) -> None: ...
