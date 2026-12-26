from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from shadouf.sdk.nodes import ArrowStream, Binding, Column, Gpu, Minimum, Pattern, Plan, Secret, SecretHandle, Seed, Value, node


@node()
def listed(data: ArrowStream, *, names: list[str] = []) -> None: ...


@node()
def bare(data: ArrowStream, *, token: SecretHandle) -> None: ...


@dataclass(frozen=True)
class Result:
    data: ArrowStream
    token: Value[SecretHandle]


@node()
def returned(data: ArrowStream) -> Result:
    return Result(data, data)
