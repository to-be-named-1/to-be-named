from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from shadouf.sdk.nodes import ArrowStream, Binding, Column, Gpu, Minimum, Pattern, Plan, Secret, SecretHandle, Seed, Value, node


@node(plan="spark")
def spark(data: ArrowStream) -> None: ...


@node(plan="ibis")
def quoted(data: ibis.Table) -> ibis.Table:
    return data


@node(plan="ibis", dialects=["snowflake"])
def listed(data: ibis.Table) -> ibis.Table:
    return data


@node(gpu=Gpu.SOMETIMES)
def unknown(data: ArrowStream) -> None: ...


@node(plan=Spark.IBIS)
def unimported(data: ArrowStream) -> None: ...


@dataclass(frozen=True)
class Frames:
    data: pl.LazyFrame


@node(plan="polars")
def framed(data: pl.LazyFrame) -> Frames:
    return Frames(data)
