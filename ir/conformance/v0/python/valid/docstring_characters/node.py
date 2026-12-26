from shadouf.sdk.nodes import MemoryClass, node


@node(version=1, memory_class=MemoryClass.FIXED)
def clean(*, text: str = "\ufffd \U0001f600") -> None:
    r"""Remove the \ud800 character.

    Args:
        text: The \uffff character, as text.
    """
