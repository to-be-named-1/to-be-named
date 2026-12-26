from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from shadouf.sdk.nodes import ArrowStream, Binding, Column, Gpu, Minimum, Pattern, Plan, Secret, SecretHandle, Seed, Value, node


@node()
def dated(data: ArrowStream, *, since: datetime = datetime(2026, 1, 1)) -> None: ...


@node()
def preset(data: ArrowStream, *, token: Annotated[SecretHandle, Secret()] = 'ref') -> None: ...
