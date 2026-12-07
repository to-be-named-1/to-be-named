from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from sdk.nodes import ArrowStream, Binding, Column, Minimum, Seed, Value, node


@node(plan="polars")
def converts(data: pl.LazyFrame) -> ibis.Table:
    return data


@node()
def frames(data: ArrowStream) -> pd.DataFrame:
    return data
