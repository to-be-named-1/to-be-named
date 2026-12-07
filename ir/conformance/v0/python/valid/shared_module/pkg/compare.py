import ibis
import pkg.common
from pkg.common import Operator
from sdk.nodes import node


@node(plan="ibis", version=1, memory_class="streaming")
def compare(data: ibis.Table, *, operator: Operator = "lt", strict: pkg.common.Strict = "gt") -> pkg.common.Compared:
    return pkg.common.Compared(data, data.count())
