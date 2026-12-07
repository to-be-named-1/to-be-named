import dataclasses

import pytest

from sdk import formats, nodes, reading


def test_node_returns_the_function_unchanged() -> None:
    def build() -> None: ...

    assert nodes.node(plan="ibis", version=1, tags=["a"], memory_class="streaming")(build) is build


@pytest.mark.parametrize(
    "marker",
    [nodes.Minimum(0), nodes.Column(of="data"), nodes.Binding(), nodes.Seed()],
    ids=lambda marker: type(marker).__name__,
)
def test_markers_are_immutable(marker: object) -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        marker.__setattr__("of", "other")


def test_value_is_defined_without_its_extras_being_imported() -> None:
    assert nodes.Value.__name__ == "Value"


def test_node_code_names_the_stream_that_formats_define() -> None:
    assert nodes.ArrowStream is formats.ArrowStream


def test_reading_gives_the_reader_of_node_code() -> None:
    assert callable(reading.read)
