"""Durations as a writer gives them: exact, and up to the longest."""

from datetime import timedelta

from shadouf.sdk.nodes import MemoryClass, node


@node(version=1, memory_class=MemoryClass.FIXED)
def wait(
    *,
    none: timedelta = timedelta(),
    microsecond: timedelta = timedelta(microseconds=1),
    ten_microseconds: timedelta = timedelta(microseconds=10),
    exact: timedelta = timedelta(seconds=59.123456),
    half: timedelta = timedelta(milliseconds=3500),
    no_minutes: timedelta = timedelta(hours=1, seconds=3),
    carried: timedelta = timedelta(minutes=90),
    weeks: timedelta = timedelta(weeks=1, hours=12),
    just_below_longest: timedelta = timedelta(days=106_751, microseconds=-1),
    longest: timedelta = timedelta(days=106_751),
) -> None: ...
