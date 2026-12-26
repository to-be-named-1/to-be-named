from typing import Annotated

from shadouf.sdk.nodes import ArrowStream, Column, Maximum, Minimum, Pattern, Title, node

LOW = 1


@node()
def marked(
    data: ArrowStream,
    *,
    named: Annotated[int, Minimum(LOW)],
    keyed: Annotated[int, Minimum(n=1)],
    starred: Annotated[int, Minimum(*[1])],
    boolean: Annotated[int, Maximum(True)],
    none: Annotated[int, Maximum()],
    two: Annotated[int, Maximum(1, 2)],
    broken: Annotated[str, Pattern("(")],
    number: Annotated[str, Pattern(1)],
    title: Annotated[str, Title(1)],
    positional: Annotated[str, Column("data")],
    port: Annotated[str, Column(of=1)],
    misnamed: Annotated[str, Column(on="data")],
    expanded: Annotated[str, Column(**{"of": "data"})],
    builtin: Annotated[int, len("a")],
    missing: Annotated[int, Missing(1)],
) -> None: ...
