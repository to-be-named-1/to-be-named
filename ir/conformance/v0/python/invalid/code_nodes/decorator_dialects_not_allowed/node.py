from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from shadouf.sdk.nodes import ArrowStream, Binding, Column, Gpu, Minimum, Pattern, Plan, Secret, SecretHandle, Seed, Value, node


@node(plan=Plan.POLARS, dialects=["snowflake"])
def lazy(data: pl.LazyFrame) -> pl.LazyFrame:
    return data
