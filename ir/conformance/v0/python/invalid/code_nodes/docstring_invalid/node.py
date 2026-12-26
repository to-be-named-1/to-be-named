from shadouf.sdk.nodes import node


@node()
def described(*, first: int, second: int) -> None:
    """Remove the \ud800 character.

    Args:
        first: The \uffff character.
        second: A \u00e9 character.
    """


@node()
def argument(*, first: int) -> None:
    """Remove a character.

    Args:
        first: The \ufdd0 character,
            on a second line.
    """
