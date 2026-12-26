"""One error for a name bound twice, whatever the name is used for."""

from dataclasses import dataclass
from dataclasses import dataclass
from datetime import timedelta
from datetime import timedelta as Length
from datetime import timedelta as Length

import ibis
from shadouf.sdk.nodes import ArrowStream, Plan, node
from shadouf.sdk.nodes import Plan


@node(plan=Plan.IBIS)
def argument(data: ibis.Table) -> ibis.Table: ...


@node()
def defaulted(*, length: timedelta = Length(days=1)) -> None: ...


@dataclass(frozen=True)
class Result:
    data: ArrowStream


@node()
def returned() -> Result: ...
