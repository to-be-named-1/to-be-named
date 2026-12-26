from dataclasses import dataclass

from common import Conflicting, Item, Key, Misplaced, NotASeed, Optional, Seeded, Twice, Unknown, Unsupported
from shadouf.sdk.nodes import ArrowStream, Value, node


@dataclass(frozen=True)
class Result:
    key: Value[Key]


@node()
def aliased(
    data: ArrowStream,
    other: ArrowStream | None = None,
    *,
    unsupported: Unsupported,
    misplaced: Misplaced,
    twice: Twice,
    conflicting: Conflicting,
    unknown: Unknown,
    optional: Optional,
    item: Item,
    not_a_seed: NotASeed,
    first: Seeded,
    second: Seeded,
) -> Result: ...
