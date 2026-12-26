from collections.abc import Sequence
from typing import Annotated

from shadouf.sdk.nodes import (
    ArrowStream,
    Binding,
    Column,
    ColumnSelector,
    Gpu,
    Grouping,
    Maximum,
    MemoryClass,
    Minimum,
    Order,
    Pattern,
    Secret,
    SecretHandle,
    Seed,
    SideEffectTarget,
    Title,
    node,
)


@node(version=2, gpu=Gpu.NONE, memory_class=MemoryClass.FIXED, memory_overhead="512Mi")
def deliver(
    data: ArrowStream,
    *,
    key: Annotated[str, Column(of="data"), Order()],
    groups: Annotated[Sequence[str], ColumnSelector(of="data"), Grouping()] = [],
    target: Annotated[str, Binding(), SideEffectTarget(), Title("Target system")],
    token: Annotated[SecretHandle, Secret()],
    salt: Annotated[SecretHandle, Secret(), Title("Hash salt")],
    batch: Annotated[int, Minimum(1), Maximum(10000)] = 500,
    prefix: Annotated[str, Pattern("^[a-z]+$")] = "run",
    seed: Annotated[int, Seed()] = 0,
) -> None:
    """Send rows to an external system in batches."""
