from enum import StrEnum

from sdk.nodes import ArrowStream, node


class Plan(StrEnum):
    IBIS = "ibis"


@node(plan=Plan.IBIS)
def own(data: ArrowStream) -> None: ...
