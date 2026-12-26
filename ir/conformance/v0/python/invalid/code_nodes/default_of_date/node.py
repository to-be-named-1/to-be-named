from datetime import date, timedelta

from shadouf.sdk.nodes import node

YEAR = 2026


@node()
def dated(
    *,
    computed: date = date(YEAR, 1, 1),
    keyword: timedelta = timedelta(days=YEAR),
    text: date = "2026-01-01",
    number: timedelta = 7,
    swapped: timedelta = date(2026, 1, 1),
    other: date = max(1, 2),
    negative: timedelta = timedelta(days=-1),
) -> None: ...
