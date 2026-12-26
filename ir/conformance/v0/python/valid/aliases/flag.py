import datetime as dt
import typing
from typing import TYPE_CHECKING

import shadouf.sdk.nodes as s
from shadouf.sdk.nodes import Column as Col

if TYPE_CHECKING:
    import polars as pl


@s.node(plan=s.Plan.POLARS, version=1, memory_class=s.MemoryClass.FIXED)
def flag(
    rows: pl.LazyFrame,
    *,
    column: typing.Annotated[str, Col(of="rows")],
    horizon: dt.timedelta = dt.timedelta(minutes=90),
) -> pl.LazyFrame:
    return rows
