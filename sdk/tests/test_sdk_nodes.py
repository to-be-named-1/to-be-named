import dataclasses
import io
import json
import logging

import pytest

import shadouf.ir.reader
from shadouf.sdk import formats, nodes, reading


def test_node_returns_the_function_unchanged() -> None:
    def build() -> None: ...

    marked = nodes.node(plan=nodes.Plan.IBIS, version=1, tags=["a"], memory_class=nodes.MemoryClass.FIXED)(build)

    assert marked is build


@pytest.mark.parametrize(
    "marker",
    [nodes.Minimum(0), nodes.Column(of="data"), nodes.Binding(), nodes.Seed()],
    ids=lambda marker: type(marker).__name__,
)
def test_markers_are_immutable(marker: object) -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        marker.__setattr__("of", "other")


def test_node_code_names_the_enums_the_reader_defines() -> None:
    assert (nodes.Plan, nodes.Gpu, nodes.MemoryClass) == (
        shadouf.ir.reader.Plan,
        shadouf.ir.reader.Gpu,
        shadouf.ir.reader.MemoryClass,
    )


def test_a_secret_handle_has_no_text_form() -> None:
    handle = nodes.SecretHandle("tenant/warehouse-key")
    renderings = [
        lambda: str(handle),
        lambda: f"{handle}",
        lambda: f"{handle!s}",
        lambda: "%s" % handle,  # noqa: UP031 - %-formatting calls str(), another path than format()
        lambda: format(handle, ""),
    ]

    for render in renderings:
        with pytest.raises(TypeError, match="no text form"):
            render()
    with pytest.raises(TypeError):
        json.dumps(handle)


def test_logging_a_secret_handle_shows_no_name(capsys: pytest.CaptureFixture[str]) -> None:
    stream = io.StringIO()
    logger = logging.getLogger("test_sdk_nodes.secret")
    logger.addHandler(logging.StreamHandler(stream))
    # pytest's own capture handler raises on a failed formatting; the standard library's handler reports it.
    logger.propagate = False

    # Built on its own line: the traceback the logging module prints quotes the line that logs.
    handle = nodes.SecretHandle("tenant/warehouse-key")
    logger.error("token %s", handle)

    # The logging module reports the failed formatting on stderr, naming the arguments by repr.
    err = capsys.readouterr().err
    assert "SecretHandle(<hidden>)" in err
    assert "warehouse-key" not in stream.getvalue() + err


def test_a_secret_handle_shows_no_name() -> None:
    handle = nodes.SecretHandle("tenant/warehouse-key")

    assert repr(handle) == f"{handle!r}" == "SecretHandle(<hidden>)"


def test_a_secret_handle_gives_no_value_without_a_provider() -> None:
    with pytest.raises(RuntimeError, match="no secret provider is bound"):
        nodes.SecretHandle("tenant/warehouse-key").value()


def test_value_is_defined_without_its_extras_being_imported() -> None:
    assert nodes.Value.__name__ == "Value"


def test_node_code_names_the_stream_that_formats_define() -> None:
    assert nodes.ArrowStream is formats.ArrowStream


def test_reading_gives_the_reader_of_node_code() -> None:
    assert callable(reading.read)
