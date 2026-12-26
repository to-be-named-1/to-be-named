"""Each parameter's annotation, or the place named, uses a name bound in another kind of statement that may not run."""

import contextlib
import sys
import typing
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, Annotated, Literal

import ibis
from shadouf.sdk.nodes import ArrowStream, node

if sys.version_info >= (3, 14):
    from datetime import date as InIf
elif sys.platform == "win32":
    from datetime import date as InElif
else:
    from datetime import date as InElse

try:
    from datetime import date as InTry
except ImportError as InExceptAs:
    from datetime import date as InExcept
else:
    from datetime import date as InTryElse
finally:
    from datetime import date as InFinally

try:
    from datetime import date as InTryStar
except* ImportError:
    pass

with contextlib.suppress(ImportError) as InWithAs:
    from datetime import date as InWith

for InForTarget in ():
    from datetime import date as InFor

while sys.argv:
    from datetime import date as InWhile
    break

match sys.platform:
    case "win32":
        from datetime import date as InMatch
    case InMatchCapture:
        pass

if TYPE_CHECKING:
    if sys.platform == "win32":
        from datetime import date as InNestedCondition

if not TYPE_CHECKING:
    pass
else:
    from datetime import date as InElseOfNot

if sys.platform == "win32":
    str = bytes
    Assigned: typing.Any = Literal["a"]
    type Alias = Literal["a"]
    from shadouf.sdk.nodes import Minimum, Plan
    from dataclasses import dataclass as frozen_class
    from datetime import timedelta as Length

    @dataclass(frozen=True)
    class Result:
        data: ArrowStream

    def Function() -> None: ...

if (Walrus := timedelta):
    pass

if [WalrusInLoop := day for day in ()]:
    pass

from datetime import date as OutsideAsWell

if sys.platform == "win32":
    from datetime import datetime as OutsideAsWell


@node()
def imported(
    *,
    a: InIf,
    b: InElif,
    c: InElse,
    d: InTry,
    e: InExcept,
    f: InTryElse,
    g: InFinally,
    h: InTryStar,
    i: InWith,
    j: InFor,
    k: InWhile,
    l: InMatch,
    m: InNestedCondition,
    n_: InElseOfNot,
    o: OutsideAsWell,
) -> None: ...


@node()
def bound(
    *,
    a: InExceptAs,
    b: InWithAs,
    c: Sequence[InForTarget],
    d: InMatchCapture,
    e: Assigned,
    f: Alias,
    g: Walrus,
    h: Function,
    i: str,
    j: WalrusInLoop,
) -> None: ...


@node(plan=Plan.IBIS)
def argument(data: ibis.Table) -> ibis.Table: ...


@node()
def marked(*, limit: Annotated[int, Minimum(1)]) -> None: ...


@node()
def returned() -> Result: ...


@node()
def defaulted(*, length: timedelta = Length(days=1)) -> None: ...


@frozen_class(frozen=True)
class Decorated:
    data: ArrowStream


@node()
def decorated() -> Decorated: ...
