from collections.abc import Sequence
from dataclasses import dataclass

from shadouf.sdk.nodes import ArrowStream, Value, node


@node()
def untyped(data: ArrowStream): ...


@dataclass(frozen=True)
class Fields:
    Data: ArrowStream
    missing: Missing
    count: Value[int | str]
    optional: ArrowStream | None
    many: Sequence[ArrowStream]


@node()
def fields() -> Fields: ...


class Plain:
    data: ArrowStream


@dataclass
class Bare:
    data: ArrowStream


@dataclass(frozen=False)
class Thawed:
    data: ArrowStream


@sorted(frozen=True)
class Sorted:
    data: ArrowStream


@node()
def plain() -> Plain: ...


@node()
def bare() -> Bare: ...


@node()
def thawed() -> Thawed: ...


@node()
def other() -> Sorted: ...


@node()
def unresolved() -> Missing: ...


@node()
def optional() -> ArrowStream | None: ...


@node()
def many() -> Sequence[ArrowStream]: ...
