import datetime as dt
import typing
from typing import TYPE_CHECKING

import sdk.nodes as s
from sdk.nodes import Column as Col

if TYPE_CHECKING:
    import polars as pl


@s.node(plan="polars", version=1, memory_class="streaming")
def flag(
    rows: pl.LazyFrame,
    *,
    column: typing.Annotated[str, Col(of="rows")],
    horizon: dt.timedelta = dt.timedelta(minutes=90),
) -> pl.LazyFrame:
    return rows
