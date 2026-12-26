from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from shadouf.sdk.nodes import ArrowStream, Binding, Column, Gpu, Minimum, Pattern, Plan, Secret, SecretHandle, Seed, Value, node


@node()
def wrong(data: ArrowStream, *, name: Annotated[str, Minimum(0)] = "x") -> None: ...


@node()
def text(data: ArrowStream, *, token: Annotated[str, Secret()]) -> None: ...


@node()
def matched(data: ArrowStream, *, token: Annotated[SecretHandle, Secret(), Pattern("^a")]) -> None: ...
