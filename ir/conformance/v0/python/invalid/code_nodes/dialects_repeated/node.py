import ibis
from shadouf.sdk.nodes import Plan, node


@node(plan=Plan.IBIS, dialects=["snowflake", "bigquery", "snowflake"])
def pushed(data: ibis.Table) -> ibis.Table:
    return data
