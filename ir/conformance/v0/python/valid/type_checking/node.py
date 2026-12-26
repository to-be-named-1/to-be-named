# Imports made only for type checking, under the condition's qualified name.
import typing

from shadouf.sdk.nodes import MemoryClass, node

if typing.TYPE_CHECKING:
    from datetime import date


@node(version=1, memory_class=MemoryClass.FIXED)
def since(*, day: date) -> None: ...
