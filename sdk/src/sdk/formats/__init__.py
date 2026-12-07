"""Format types: what every implementation of a type shares, and the forms in which node code holds its data."""

from typing import Protocol


class ArrowStream(Protocol):
    """Tabular data as an Arrow C stream: any object that exports one, such as a pyarrow, Polars or DuckDB result.

    Eager node code takes its tabular inputs and returns its tabular outputs as streams. Whoever receives a stream
    reads its data at most once: reading an input a second time fails, and the runtime reads each returned stream
    once, in no stated order and possibly concurrently.
    """

    def __arrow_c_stream__(self, requested_schema: object | None = None) -> object: ...
