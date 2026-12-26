from collections.abc import Mapping, Sequence
from typing import Annotated

from shadouf.sdk.nodes import (
    ArrowStream,
    Binding,
    Column,
    ColumnSelector,
    Grouping,
    Maximum,
    Order,
    Pattern,
    Secret,
    Seed,
    SideEffectTarget,
    node,
)


@node()
def roles(
    data: ArrowStream,
    *,
    group: Annotated[str, Grouping()],
    order: Annotated[Sequence[str], Order()],
    seed: Annotated[str, Seed()],
    fraction: Annotated[float, Seed()],
    target: Annotated[str, SideEffectTarget()],
) -> None: ...


@node()
def formats(
    data: ArrowStream,
    *,
    most: Annotated[str, Maximum(1)],
    text: Annotated[int, Pattern("a")],
    column: Annotated[int, Column(of="data")],
    selector: Annotated[Sequence[int], ColumnSelector(of="data")],
    binding: Annotated[int, Binding()],
    secret: Annotated[int, Secret()],
    listed: Sequence[Annotated[str, Column(of="data")]],
    mapped: Mapping[str, Annotated[str, Binding()]],
    seeds: Sequence[Annotated[int, Seed()]],
) -> None: ...
