from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal

import ibis
import pandas as pd
import polars as pl
from sdk.nodes import ArrowStream, Binding, Column, Minimum, Seed, Value, node


def make() -> int:
    return 1


@node()
def computed(data: ArrowStream, *, limit: int = make()) -> None: ...
