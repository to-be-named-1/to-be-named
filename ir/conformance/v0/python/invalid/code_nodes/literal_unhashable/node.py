"""A mapping's key or a set's member that Python cannot hash, wherever a literal is read."""

from collections.abc import Mapping, Sequence
from datetime import timedelta
from typing import Annotated, Literal

from shadouf.sdk.nodes import ArrowStream, Minimum, node


@node()
def defaults(
    *,
    key: Mapping[str, int] = {[1]: 2},
    member: Sequence[int] = {[1]},
    nested: Sequence[Mapping[str, int]] = [{"a": 1}, {[1]: 2}],
    argument: timedelta = timedelta(days={[1]: 2}),
) -> None: ...


@node()
def annotations(*, mode: Literal[{[1]: 2}], limit: Annotated[int, Minimum({[1]})]) -> None: ...


@node(tags=[{[1]: 2}])
def decorated() -> None: ...


@node()
def inputs(data: Sequence[ArrowStream] = {[1]: 2}) -> None: ...
