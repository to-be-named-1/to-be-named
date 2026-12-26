import ibis
from shadouf.sdk.nodes import Plan, node


@node(tags=["joins\n"])
def tagged() -> None: ...


@node(memory_overhead="1Gi\n")
def held() -> None: ...


@node(plan=Plan.IBIS, dialects=["snowflake\n"])
def named(data: ibis.Table) -> ibis.Table: ...
