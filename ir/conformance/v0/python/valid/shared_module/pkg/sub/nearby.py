import ibis
from shadouf.sdk.nodes import MemoryClass, Plan, node

from .. import common
from ..common import Compared


@node(plan=Plan.IBIS, version=1, memory_class=MemoryClass.FIXED)
def nearby(data: ibis.Table, *, operator: common.Operator) -> Compared:
    return Compared(data, data.count())
