"""Dates and durations in a list or a mapping are built, as a single one is, and a date-time is never a default."""

from collections.abc import Mapping, Sequence
from datetime import date, datetime, timedelta
from typing import Annotated

from shadouf.sdk.nodes import Title, node

FIRST = date(2026, 1, 31)


@node()
def texts(
    *,
    durations: Sequence[timedelta] = ["PT90M"],
    dates: Sequence[date] = ["2026-01-31", date(2026, 1, 31), "banana"],
    mapped: Mapping[str, timedelta] = {"a": timedelta(days=1), "b": "P1D"},
    nested: Sequence[Mapping[str, Sequence[date]]] = [{"a": [date(2026, 1, 31), "2026-01-31"]}],
    titled: Sequence[Annotated[timedelta, Title("A wait")]] = ["PT1H"],
) -> None: ...


@node()
def items(
    *,
    named: Sequence[date] = [FIRST],
    unpacked: Sequence[date] = [*[date(2026, 1, 31)]],
    swapped: Sequence[date] = [timedelta(days=1)],
    beyond: Sequence[timedelta] = [timedelta(days=106_752), timedelta(days=-1)],
    impossible: Sequence[date] = [date(2026, 2, 30)],
    single: Sequence[date] = date(2026, 1, 31),
    text: Sequence[date] = "2026-01-31",
    flat: Sequence[Sequence[date]] = ["2026-01-31"],
) -> None: ...


@node()
def keys(
    *,
    unhashable: Mapping[str, date] = {[1]: date(2026, 1, 31)},
    computed: Mapping[str, date] = {str(1): date(2026, 1, 31)},
    unpacked: Mapping[str, date] = {**{"a": date(2026, 1, 31)}},
    number: Mapping[str, date] = {1: date(2026, 1, 31)},
    listed: Mapping[str, date] = [date(2026, 1, 31)],
) -> None: ...


@node()
def times(
    *,
    text: Sequence[datetime] = ["2026-01-31T00:00:00Z"],
    built: Mapping[str, datetime] = {"a": datetime(2026, 1, 31)},
) -> None: ...
