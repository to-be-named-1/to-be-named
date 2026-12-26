# How the descriptions of a node and its parameters are taken from docstrings.
from shadouf.sdk.nodes import MemoryClass, node


@node(version=1, memory_class=MemoryClass.FIXED)
def sections(*, first: int, second: int, third: int) -> None:
    """Describe the sections.

    Args:
        The parameters, in their order.

        first: The first,

            after a blank line.
        second (int): The second: with a colon.

    The rest of the description.
    """


@node(version=1, memory_class=MemoryClass.FIXED)
def only_arguments(*, limit: int) -> None:
    """
    Args:
        limit: The limit.
    """


@node(version=1, memory_class=MemoryClass.FIXED)
def undescribed(*, limit: int) -> None: ...
