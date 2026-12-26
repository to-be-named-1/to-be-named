# An enum of the root's own, named like the SDK's, is not the SDK's.
from enum import StrEnum

from shadouf.sdk.nodes import ArrowStream, node


class Plan(StrEnum):
    IBIS = "ibis"


@node(plan=Plan.IBIS)
def own(data: ArrowStream) -> None: ...
