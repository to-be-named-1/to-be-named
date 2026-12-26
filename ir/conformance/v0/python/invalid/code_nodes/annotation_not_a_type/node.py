from collections.abc import Mapping, Sequence
from typing import Annotated, Literal

import common
from common import Absent, Mode
from shadouf.sdk.nodes import Minimum, node

type Many[T] = Sequence[T]
Level: type = int


def helper() -> None: ...


@node()
def names(
    *,
    member: Mode.fast,
    called: helper().Table,
    helped: helper,
    imported: Absent,
    dotted: common.Absent,
    assigned: Level,
) -> None: ...


@node()
def types(
    *,
    union: int | str,
    optional: int | None,
    half: Missing | None,
    number: 3,
    items: list,
    pairs: dict,
    read_only: dict[str, int],
    bare: Sequence,
    foreign: complex,
    generic: Many[int],
    two: Sequence[int, str],
    unmarked: Annotated[int],
    keyed: Mapping[int, str],
    subscripted: Missing[int],
    listed: Sequence[Missing],
    mapped: Mapping[str, Missing],
    nested: Sequence[int | None],
    marked: Mapping[str, Annotated[int | None, Minimum(1)]],
) -> None: ...
