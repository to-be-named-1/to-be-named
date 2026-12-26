"""Dates and durations built inside lists and mappings, at any depth."""

import datetime
from collections.abc import Mapping, Sequence
from datetime import date
from datetime import timedelta as length
from typing import Annotated

from shadouf.sdk.nodes import MemoryClass, Title, node

type Waits = Sequence[Annotated[length, Title("A wait")]]


@node(version=1, memory_class=MemoryClass.FIXED)
def retry(
    *,
    waits: Waits = [length(seconds=0.5), length(minutes=90)],
    holidays: Sequence[date] = (date(2026, 1, 1), datetime.date(2026, 12, 25)),
    by_name: Mapping[str, length] = {"first": length(days=106_751), "second": length()},
    nested: Sequence[Mapping[str, Sequence[date]]] = [{"a": [date(2026, 1, 31)], "b": []}, {}],
    no_waits: Sequence[length] = [],
    no_times: Sequence[datetime.datetime] = [],
    no_names: Mapping[str, datetime.datetime] = {},
) -> None: ...
