import ibis
import pkg.common
from pkg.common import Operator
from shadouf.sdk.nodes import MemoryClass, Plan, node


@node(plan=Plan.IBIS, version=1, memory_class=MemoryClass.FIXED)
def compare(data: ibis.Table, *, operator: Operator = "lt", strict: pkg.common.Strict = "gt") -> pkg.common.Compared:
    return pkg.common.Compared(data, data.count())
