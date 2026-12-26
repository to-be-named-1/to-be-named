"""The reader and the IR schema state many of the same rules separately; this test looks for a disagreement.

It builds nodes from the types, markers and arguments of the Python interface (docs/ir/03-node-types.md), most of
them valid, with values around the IR's limits and lists that may repeat a member. A node read without errors must give
a document that the schema accepts, whose numbers the YAML subset can hold and whose durations are as long as the code
says, which no schema checks. A type or marker added to the interface
is added here, or this test does not cover it.

It does not look for crashes of the reader: too few of its files are wrong in the ways that would cause one.
"""

import ast
import math
import random
import re
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from shadouf.ir.schema import schema
from shadouf.sdk.reading import read

HEADER = """from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Annotated, Literal

import ibis
import polars
from shadouf.sdk.nodes import (
    ArrowStream, Binding, Column, ColumnSelector, Gpu, Grouping, Maximum, MemoryClass, Minimum, Order, Pattern, Plan,
    Secret, SecretHandle, Seed, SideEffectTarget, Title, Value, node,
)
"""
NAMES = ("first", "second", "third", "fourth", "fifth", "sixth")
LARGEST = 2**53 - 1
INTEGERS = [0, 1, -1, 7, LARGEST, -LARGEST]
INTEGERS_BEYOND = [LARGEST + 1, -LARGEST - 1, 10**30]
FLOATS = ["0.0", "1.5", "-2.5", "1e300", "9007199254740992.0"]
FLOATS_BEYOND = ["1e400", "-1e400", str(LARGEST + 1)]
WORDS = ["''", "'a'", "'b'", "'a b'", "'é'"]
DIALECTS = ["'snowflake'", "'bigquery'", "'postgres'"]
TABLES = {"": "ArrowStream", "Plan.IBIS": "ibis.Table", "Plan.POLARS": "polars.LazyFrame"}
SCHEMAS = ("common", "connector", "document", "format_implementation", "format_type", "node_type")


def one_in(r: random.Random, n: int) -> bool:
    return r.randrange(n) == 0


def integer(r: random.Random) -> int:
    return r.choice(INTEGERS_BEYOND if one_in(r, 12) else INTEGERS)


def number(r: random.Random) -> str:
    return r.choice(FLOATS_BEYOND if one_in(r, 12) else FLOATS)


def duration(r: random.Random) -> str:
    days, microseconds = r.choice((0, 1, 106_750)), r.choice((0, 10, r.randrange(10**6)))
    return f"timedelta(days={days}, seconds={r.choice((0, r.randrange(86_400)))}, microseconds={microseconds})"


def members(r: random.Random, pool: list[str]) -> list[str]:
    """Return some of the pool, rarely with a repeated member."""
    chosen = r.sample(pool, r.randint(1, 3))
    return [*chosen, chosen[0]] if one_in(r, 12) else chosen


def annotated(annotation: str, markers: list[str]) -> str:
    return f"Annotated[{annotation}, {', '.join(markers)}]" if markers else annotation


def value_type(r: random.Random, depth: int = 0) -> tuple[str, str]:
    """Return an annotation that a parameter and a value output may both have, and a default that fits it."""
    nested = ["sequence", "mapping"] if depth < 2 else []
    title = ["Title('A title')"] if one_in(r, 4) else []
    match r.choice(["int", "float", "str", "bool", "literal", "literal", "date", "timedelta", *nested]):
        case "int":
            if one_in(r, 2):
                return annotated("int", title), str(integer(r))
            low, value, high = sorted(integer(r) for _ in range(3))
            bounds = r.choice(([f"Minimum({low})"], [f"Maximum({high})"], [f"Minimum({low})", f"Maximum({high})"]))
            return annotated("int", bounds + title), str(value)
        case "float":
            if one_in(r, 2):
                return annotated("float", title), number(r)
            low, value, high = sorted((number(r) for _ in range(3)), key=float)
            bounds = r.choice(([f"Minimum({low})"], [f"Maximum({high})"], [f"Minimum({low})", f"Maximum({high})"]))
            return annotated("float", bounds + title), value
        case "str":
            return annotated("str", r.choice(([], ["Pattern('a*')"])) + title), r.choice(WORDS)
        case "bool":
            return annotated("bool", title), r.choice(("True", "False"))
        case "date":
            return annotated("date", title), "date(2026, 1, 1)"
        case "timedelta":
            return annotated("timedelta", title), duration(r)
        case "literal":
            if one_in(r, 2):
                chosen = members(r, WORDS)
            else:
                chosen = members(r, [str(LARGEST + 1), "0", "1"] if one_in(r, 6) else list(map(str, INTEGERS)))
            return annotated(f"Literal[{', '.join(chosen)}]", title), chosen[0]
        case "sequence":
            annotation, value = value_type(r, depth + 1)
            return annotated(f"Sequence[{annotation}]", title), r.choice(("[]", f"[{value}]", f"({value},)"))
        case _:
            annotation, value = value_type(r, depth + 1)
            return annotated(f"Mapping[str, {annotation}]", title), r.choice(("{}", f"{{'k': {value}}}"))


def marked_type(r: random.Random, roles: list[str]) -> tuple[str, str | None]:
    """Return the annotation of a parameter with a format or a role, taking the role from those left, and a default."""

    def role(*fitting: str) -> list[str]:
        left = [name for name in fitting if name in roles]
        if not left or one_in(r, 2):
            return []
        roles.remove(left[0])
        return [f"{left[0]}()"]

    match r.choice(["column", "selector", "binding", "secret", "seed", "datetime"]):
        case "column":
            return annotated("str", ["Column(of='data')", *role("Order", "Grouping")]), "'a'"
        case "selector":
            return annotated("Sequence[str]", ["ColumnSelector(of='data')", *role("Grouping", "Order")]), "['a', 'b']"
        case "binding":
            return annotated("str", ["Binding()", *role("SideEffectTarget")]), "'target'"
        case "secret":
            return annotated("SecretHandle", ["Secret()", *r.choice(([], ["Title('A key')"]))]), None
        case "seed":
            return annotated("int", role("Seed")), "0"
        case _:
            return "datetime", None


def decorator(r: random.Random, plan: str) -> str:
    arguments = [
        f"version={LARGEST + 1 if one_in(r, 15) else r.choice((1, 2, LARGEST))}",
        f"memory_class={r.choice(('MemoryClass.FIXED', 'MemoryClass.SPILLING', 'MemoryClass.NON_SPILLING'))}",
    ]
    if plan:
        arguments.append(f"plan={plan}")
    if plan == "Plan.IBIS" and one_in(r, 2):
        arguments.append(f"dialects=[{', '.join(members(r, DIALECTS))}]")
    if one_in(r, 3):
        arguments.append(f"tags=[{', '.join(members(r, ["'joins'", "'tested'", "'x'"]))}]")
    if one_in(r, 3):
        arguments.append(f"gpu={r.choice(('Gpu.NONE', 'Gpu.SUPPORTED', 'Gpu.REQUIRED'))}")
    if one_in(r, 3):
        arguments += ["title='A title'", "memory_overhead='512Mi'"]
    return f"@node({', '.join(arguments)})"


def node(r: random.Random, name: str) -> str:
    plan = r.choice(list(TABLES))
    table = TABLES[plan]
    inputs = [f"data: {table}"]
    if one_in(r, 3):
        inputs.append(f"many: Sequence[{table}]")
    if one_in(r, 3):
        inputs.append(f"optional: {table} | None = None")
        if one_in(r, 2):
            inputs.append(f"optional_many: Sequence[{table}] = []")

    parameters: list[str] = []
    roles = ["Grouping", "Order", "Seed", "SideEffectTarget"]
    for index in range(r.randint(1, 4)):
        annotation, default = marked_type(r, roles) if one_in(r, 2) else value_type(r)
        written = f" = {default}" if default is not None and not one_in(r, 4) else ""
        parameters.append(f"p{index}: {annotation}{written}")

    output_class = ""
    match r.choice(["table", "class", "none"]):
        case "table":
            returned = table
        case "class":
            returned = f"Result{name}"
            fields = [f"first: {table}", *([f"second: {table}"] if one_in(r, 2) else [])]
            fields += [f"v{index}: Value[{value_type(r)[0]}]" for index in range(r.randint(0, 2))]
            output_class = f"@dataclass(frozen=True)\nclass {returned}:\n    " + "\n    ".join(fields) + "\n\n\n"
        case _:
            returned = "None"
    signature = f"{', '.join(inputs)}, *, {', '.join(parameters)}"
    description = '    """Pick rows.\n\n    Args:\n        p0: The first.\n    """\n'
    return f"{output_class}{decorator(r, plan)}\ndef {name}({signature}) -> {returned}:\n{description}"


def unrepresentable(value: object) -> bool:
    """Whether a value holds a number that the YAML subset forbids (docs/ir/02-yaml-subset.md)."""
    match value:
        case int():
            return abs(value) > LARGEST
        case float():
            return not math.isfinite(value)
        case dict():
            return any(map(unrepresentable, value.values()))
        case list():
            return any(map(unrepresentable, value))
        case _:
            return False


def lengths_in_code(source: str) -> dict[str, list[timedelta]]:
    """Return the length of each timedelta(...) in the default of each parameter that has any."""
    (function,) = (item for item in ast.parse(source).body if isinstance(item, ast.FunctionDef))
    lengths: dict[str, list[timedelta]] = {}
    for argument, default in zip(function.args.kwonlyargs, function.args.kw_defaults, strict=True):
        for call in ast.walk(default) if default else ():
            if isinstance(call, ast.Call) and ast.unparse(call.func) == "timedelta":
                length = timedelta(**{str(k.arg): ast.literal_eval(k.value) for k in call.keywords})
                lengths.setdefault(argument.arg, []).append(length)
    return lengths


def lengths_of(value: Any, schema: dict[str, Any]) -> list[timedelta]:
    """Return the length of each duration in a value of a parameter's schema."""
    if "items" in schema:
        return [length for item in value for length in lengths_of(item, schema["items"])]
    if "additionalProperties" in schema:
        return [length for item in value.values() for length in lengths_of(item, schema["additionalProperties"])]
    if schema.get("format") != "duration":
        return []
    amounts = {unit: Decimal(amount) for amount, unit in re.findall("([0-9.]+)([DHMS])", value)}
    seconds = 60 * (60 * amounts.get("H", 0) + amounts.get("M", 0)) + amounts.get("S", 0)
    return [timedelta(int(amounts.get("D", 0)), microseconds=int(10**6 * seconds))]


def lengths_in_document(document: dict[str, Any]) -> dict[str, list[timedelta]]:
    """Return the length of each duration in the default of each parameter that has any."""
    parameters = document["params"].items()
    lengths = {name: lengths_of(schema["default"], schema) for name, schema in parameters if "default" in schema}
    return {name: found for name, found in lengths.items() if found}


@pytest.fixture(scope="module")
def validator() -> Draft202012Validator:
    resources: list[tuple[str, Resource[Any]]] = [
        (f"file:///v0/{name}.schema.json", Resource.from_contents(schema(name, 0), default_specification=DRAFT202012))
        for name in SCHEMAS
    ]
    return Draft202012Validator(
        {"$ref": "file:///v0/document.schema.json"}, registry=Registry[Any]().with_resources(resources)
    )


@pytest.fixture(scope="module")
def root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("generated")


@settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.too_slow])
# Hypothesis's own random numbers favor some values, which upsets how often the wrong ones above are drawn; these are
# even, and a failure still repeats, but is not reduced to a smaller one.
@given(r=st.randoms(use_true_random=True))
def test_a_node_read_without_errors_gives_a_valid_document(
    r: random.Random, validator: Draft202012Validator, root: Path
) -> None:
    # An error in one node leaves the others' contracts, and writing and reading a file costs more than its nodes do.
    nodes = {name: node(r, name) for name in NAMES}
    (root / "nodes.py").write_text(HEADER + "\n\n".join(nodes.values()), encoding="utf-8")

    for contract in read(root, kind="node_type").contracts:
        document = contract.document(image="platform-base")
        assert validator.is_valid(document), nodes[contract.name]
        assert not unrepresentable(document), nodes[contract.name]
        assert lengths_in_document(document) == lengths_in_code(nodes[contract.name]), nodes[contract.name]
