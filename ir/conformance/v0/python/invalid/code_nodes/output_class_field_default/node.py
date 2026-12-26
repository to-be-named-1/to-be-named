from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from shadouf.sdk.nodes import ArrowStream, Binding, Column, Gpu, Minimum, Pattern, Plan, Secret, SecretHandle, Seed, Value, node


@dataclass(frozen=True)
class Result:
    data: ArrowStream
    count: Value[int] = 0


@node()
def defaulted(data: ArrowStream) -> Result:
    return Result(data)
