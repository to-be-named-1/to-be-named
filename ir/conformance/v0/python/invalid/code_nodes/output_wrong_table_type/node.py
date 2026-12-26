from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from shadouf.sdk.nodes import ArrowStream, Binding, Column, Gpu, Minimum, Pattern, Plan, Secret, SecretHandle, Seed, Value, node


@node(plan=Plan.POLARS)
def converts(data: pl.LazyFrame) -> ibis.Table:
    return data


@node()
def frames(data: ArrowStream) -> pd.DataFrame:
    return data


@dataclass(frozen=True)
class Planned:
    data: ibis.Table


@node()
def planned(data: ArrowStream) -> Planned:
    return Planned(data)
