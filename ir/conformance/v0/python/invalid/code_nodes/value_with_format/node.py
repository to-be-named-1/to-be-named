from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from sdk.nodes import ArrowStream, Binding, Column, Minimum, Seed, Value, node


@dataclass(frozen=True)
class Result:
    data: ArrowStream
    key: Value[Annotated[str, Binding()]]


@node()
def formatted(data: ArrowStream) -> Result:
    return Result(data, "")
