"""Type aliases whose errors are placed here, where they are written."""

from collections.abc import Sequence
from typing import Annotated

from shadouf.sdk.nodes import Binding, Column, Maximum, Pattern, Seed

type Unsupported = bytes
type Misplaced = Annotated[int, Pattern("a")]
type Twice = Annotated[int, Maximum(1), Maximum(2)]
type Conflicting = Annotated[str, Column(of="data"), Binding()]
type Unknown = Annotated[str, Column(of="absent")]
type Optional = Annotated[str, Column(of="other")]
type Item = Sequence[Annotated[str, Binding()]]
type NotASeed = Annotated[str, Seed()]
type Seeded = Annotated[int, Seed()]
type Key = Annotated[str, Column(of="data")]
