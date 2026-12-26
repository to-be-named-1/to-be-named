"""Strings that hold a surrogate or a noncharacter, which the data model of the IR forbids."""

from collections.abc import Mapping, Sequence
from typing import Annotated, Literal

from shadouf.sdk.nodes import ArrowStream, Column, Pattern, Title, node


@node()
def defaults(
    *,
    surrogate: str = "\ud800",
    pair: str = "\ud83d\ude00",
    noncharacter: str = "a\uffff",
    block: str = "\ufdd0",
    plane: str = "\U0010fffe",
    listed: Sequence[str] = ["a", "\udfff"],
    key: Mapping[str, int] = {"\ud800": 1},
) -> None: ...


@node()
def annotations(
    data: ArrowStream,
    *,
    mode: Literal["a", "\ud800"],
    repeated: Literal["\uffff"],
    title: Annotated[int, Title("\ud800")],
    pattern: Annotated[str, Pattern("[\ud800]")],
    column: Annotated[str, Column(of="\ud800")],
) -> None: ...


@node(title="\ufffe")
def titled() -> None: ...
