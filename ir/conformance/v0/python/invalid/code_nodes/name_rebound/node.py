from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from sdk.nodes import ArrowStream, Binding, Column, Minimum, Seed, Value, node


Column = None


@node()
def rebound(data: ArrowStream, *, key: Annotated[str, Column(of="data")]) -> None: ...
