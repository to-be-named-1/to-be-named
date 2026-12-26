from datetime import timedelta

from shadouf.sdk.nodes import node

DAYS = {"days": 1}


@node()
def lengths(
    *,
    beyond: timedelta = timedelta(days=106_751, microseconds=1),
    day_beyond: timedelta = timedelta(days=106_752),
    beyond_python: timedelta = timedelta(days=1_000_000_000),
    infinite: timedelta = timedelta(days=1e400),
    negative: timedelta = timedelta(microseconds=-1),
    unpacked: timedelta = timedelta(**DAYS),
    text: timedelta = timedelta(days="1"),
) -> None: ...
