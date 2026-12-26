from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from shadouf.sdk.nodes import ArrowStream, Binding, Column, Gpu, Minimum, Pattern, Plan, Secret, SecretHandle, Seed, Value, node


@node()
def bad(data: ArrowStream, *, limit: Annotated[int, Minimum("one")] = 1) -> None: ...


@node()
def worded(data: ArrowStream, *, token: Annotated[SecretHandle, Secret(name="key")]) -> None: ...


@node()
def positional(data: ArrowStream, *, token: Annotated[SecretHandle, Secret(False)]) -> None: ...
