import ibis
from sdk.nodes import node

from .. import common
from ..common import Compared


@node(plan="ibis", version=1, memory_class="streaming")
def nearby(data: ibis.Table, *, operator: common.Operator) -> Compared:
    return Compared(data, data.count())
