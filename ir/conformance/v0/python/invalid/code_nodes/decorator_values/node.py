import functools

import ibis
from shadouf.sdk.nodes import Plan, node

OPTIONS = {}


@node(**OPTIONS)
def expanded() -> None: ...


@node(tags=["Not An Identifier"])
def tagged() -> None: ...


@node(tags="joins")
def unlisted() -> None: ...


@node(tags=["joins", "joins"])
def repeated() -> None: ...


@node(title=3)
def titled() -> None: ...


@node(memory_overhead="1GB")
def held() -> None: ...


@node(plan=Plan.IBIS, dialects=["Snow Flake"])
def named(data: ibis.Table) -> ibis.Table:
    return data


@node(plan=Plan.IBIS, dialects="snowflake")
def quoted(data: ibis.Table) -> ibis.Table:
    return data


@(lambda function: function)
@node()
def wrapped() -> None: ...


@functools.cache
@node()
def cached() -> None: ...
