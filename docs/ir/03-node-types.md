# Node types

What a node type declares, how its parameters are typed and checked, what the platform derives instead of reading from a declaration, and how code nodes obtain their contract ([D57](../architecture/decisions/0057-node-type-contract.md)).

## Node-type documents

A node-type document, of kind `node_type`, describes one version of one node type: its contract and a reference to its implementation. The SDK generates node-type documents from a node type's code, for built-in node types and plugins alike. A node-type document MAY also be written by hand, and a reader holds it to the same rules. Built-in node types, plugins and code nodes are compiled, planned and run in the same way; none has a path of its own.

```yaml
ir_version: 0
kind: node_type
name: outliers
version: 1
title: Flag outliers
tags: [anomaly]
language: python
image: platform-base
entry_point: example_nodes.outliers:outliers
modes: [batch]
inputs:
  data: { type: tabular }
outputs:
  flagged: { type: tabular }
params:
  columns:   { type: array, format: column_selector, of: data }
  method:    { type: string, enum: [iqr, zscore, isolation_forest], default: iqr }
  threshold: { type: number, minimum: 0, default: 1.5 }
  group_by:  { type: array, format: column_selector, of: data, default: [] }
  seed:      { type: integer, default: 0 }
values:
  outlier_count: { type: integer }
grouping: { parameter: group_by }
seed: seed
gpu: supported
memory_class: non_spilling
```

## Identity and versions

- `name` is an identifier ([Documents](01-documents.md)) and `version` an integer of at least 1. Workflows reference a node type as `name@version`.
- A published version MUST NOT change, its image included; any change to a node type produces a new version.
- Names form an open namespace: any publisher may define a node type under a name of its own, and a name carries no meaning to the platform, which reasons only about the contract. Names without a qualifier are reserved to built-in node types.

## Language and plan

`language` is the language of the node type's implementation: `python`, `sql` or `command`.

A node is a **plan** if and only if its code never receives data:

| Node | Plan | Who computes the result |
|---|---|---|
| `language: python`, `plan: ibis`: code that receives tables with a schema but no data or connection, and returns an Ibis expression over them | Yes | The engine the planner chooses: DuckDB in process, or a warehouse |
| `language: python`, `plan: polars`: code that receives Polars lazy frames over inputs that hold no data, and returns a lazy frame built from them | Yes | Polars, in process |
| `language: sql` | Yes, always | The engine the planner chooses; the query compiles through Ibis |
| `language: python` without `plan` | No: eager | The node's code |
| `language: command` | No: eager | The command-line tool, as a unit of its own |

A plan can be fused with its neighbors into one query or lazy plan, and its output contract derived before it runs. An Ibis or SQL plan can also be pushed down to a warehouse. An eager node runs as written. Python code that computes data itself, with Ibis, Polars or any other library, is eager. Column lineage does not depend on whether a node is a plan ([D59](../architecture/decisions/0059-column-lineage.md)).

`plan` MAY appear only with `language: python`. A reader MUST hold a node to its `plan`, whoever wrote the node-type document, by building the plan before any run:

- The builder receives only inputs that hold no data: unbound Ibis tables, or Polars lazy frames whose sources fail when read. Code that needs data therefore fails as it is built, and the reader MUST reject the node.
- The builder MUST return the kind of plan that `plan` names: an Ibis expression or a Polars lazy frame. Otherwise the reader MUST reject the node, stating what the builder returned.
- Every leaf of the returned plan MUST be one of the inputs given to the builder, which the derivation request names, or a constant that travels inside the compiled plan: a literal of an Ibis plan, or a frame held inside a serialized Polars plan. A table that an Ibis builder creates in memory compiles into a reference to a table registered in the builder's own session, and the reader MUST reject it ([D62](../architecture/decisions/0062-source-reads-and-publication.md)).
- A builder's result MUST depend only on the input contracts and parameter values, by which built plans are cached. A value that varies between runs, such as the time of the run, is passed as a parameter.
- A plan MAY call functions that run inside the engine, over columns or over batches of rows. The platform cannot analyze them, so each capability they hide degrades on its own: the columns they produce have task-level lineage, for example.
- A SQL node's query MUST parse and compile in its dialect.

A reader reports these errors when the node is edited and when the SDK generates the node type, so that none first appears in a run.

Plans are built only in the data plane, in units that receive contracts and parameter values but no data, credentials or network. The result is the plan's output contracts and its compiled plan, the query in the dialect of the engine chosen for it or the serialized lazy plan, with the expressions of its value outputs, the secrets the plan reads, by logical name and never by value, and the Python functions an Ibis plan calls, each with its name in the query, the callable serialized, its parameter and return types, its kind and its decorator's options. The engine's own functions do not travel. Derivation also binds an Ibis or SQL plan's compiled query on DuckDB over empty inputs and reports, as a note, every output column whose type DuckDB returns wider than its derived contract; it refuses nothing ([D57](../architecture/decisions/0057-node-type-contract.md), [D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md)). A unit that runs the node runs the compiled plan and never calls the builder. Results are cached per tenant by node-type version and image, input contracts, parameter values and, for a compiled plan, its dialect. The control plane never runs a node's code.

`image` is `platform-base`, the platform's base image, or an image digest. `entry_point` is a Python callable written `module:function` for `python`, the query for `sql`, and an executable for `command`.

A node type whose plan compiles through Ibis, with `plan: ibis` or `language: sql`, lists in `dialects` the warehouse dialects it supports, each once; DuckDB, the engine in process, is always supported. A Polars plan or an eager node type MUST NOT list dialects. `modes` lists the execution modes the node type supports, and is `[batch]`.

A node type states what its implementation can run on, never where it runs; the planner chooses, and a workflow may override the choice for a node among the engines the node is eligible for ([D57](../architecture/decisions/0057-node-type-contract.md)).

## Ports

`inputs` and `outputs` map port names, which are identifiers, to ports. A port's `type` is a format type, such as `tabular`.

- An input MAY be `optional`, and MAY accept `many` edges, which reach it in the order they are written.
- An output declares no mode. The origin of its contract follows from the node: derived for plan nodes, stated where a contract is stated for the output before the run, and observed otherwise, known once the node runs ([D41](../architecture/decisions/0041-ir-text-form-round-trip-and-structure.md), [D78](../architecture/decisions/0078-contract-origin-of-node-outputs.md)).

The derived output contracts of plan nodes are computed when their plans are built, as described above.

## Parameters

`params` maps parameter names, which are identifiers, to parameter schemas. A parameter schema uses a profile of JSON Schema 2020-12 in which every construct has a counterpart among CEL's types:

| `type` | `format` | CEL type |
|---|---|---|
| `string` | | `string` |
| `string` | `date-time` | `timestamp` |
| `string` | `duration` | `duration` |
| `string` | `date` | `string`, holding a date |
| `integer` | | `int` |
| `number` | | `double` |
| `boolean` | | `bool` |
| `array` | | `list` of `items` |
| `object` | | `map` from string to `additionalProperties` |

A **duration** is a string of `P`, then days (`D`), hours (`H`), minutes (`M`) and seconds (`S`) in this order, each optional and at least one present, with `T` before the first of hours, minutes and seconds ([D91](../architecture/decisions/0091-text-form-of-durations.md)):

- Each amount is a whole number of one or more digits. Seconds MAY have a fraction of one to six digits after a point.
- Weeks, months, years, exponents and signs MUST NOT appear, and a day is 24 hours.
- Its length MUST be at most 106,751 days, the most that CEL's `duration` holds in whole days.
- Any amounts are accepted: `PT90M` and `PT1H30M` are equal, since durations are compared by length and never by text. A writer that computes the text MUST write hours below 24, and minutes and seconds below 60, MUST leave out parts that are zero and the zeros that end a fraction, and MUST write `PT0S` for a duration of no length.

A reader MUST hold a duration to these rules, not to those that a JSON Schema library has for the format, which refuse fractions and accept months.

A **date** is written as the `full-date` of [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339), `YYYY-MM-DD`, the text that JSON Schema's format `date` names.

The platform adds four formats:

| `format` | On | Meaning |
|---|---|---|
| `column` | `string` | One column of the input port named by `of` |
| `column_selector` | `array` | Columns of the input port named by `of`, selected by name, pattern or type ([D46](../architecture/decisions/0046-control-flow-constructs.md)) |
| `binding` | `string` | A logical name, bound to a resource per environment ([D41](../architecture/decisions/0041-ir-text-form-round-trip-and-structure.md)) |
| `secret` | `string` | The logical name of a secret, bound per environment; expressions never see it ([D40](../architecture/decisions/0040-protocol-between-the-control-and-data-planes.md), [D41](../architecture/decisions/0041-ir-text-form-round-trip-and-structure.md)) |

A column selector names which columns a node acts on; the columns of the input itself come from the upstream schema, never from the node type.

Besides `type`, and `format`, `of`, `items` and `additionalProperties` where the tables above use them, a parameter schema MAY state `enum`, `minimum`, `maximum`, `pattern`, `default`, `title` and `description`, and nothing else. A `default` MUST satisfy the parameter schema that states it, its `type`, `format` and constraints included, and a reader MUST check it when it reads the document: the IR's own schema cannot compare the two. A parameter without a `default` is required. An integer is accepted where a number is expected; a number is never accepted where an integer is expected.

A `secret` parameter holds a value that the node's computation uses, such as the key of a keyed hash; credentials for storage and services reach connectors, never node code. No item or value of a node type's collection parameter is a secret. A node reading a secret is never served from cache, and the outputs downstream of it are reused only through content-addressed keys ([D8](../architecture/decisions/0008-cache-keying.md), [D57](../architecture/decisions/0057-node-type-contract.md)).

### Values and expressions

A node in a workflow gives each parameter a fixed value or a CEL expression, and every value is held to the parameter's schema:

- A reader MUST check an expression's type against the parameter before any run.
- For a parameter with an `enum`, a reader MUST accept an expression only if every value it can produce is in the `enum`: a literal, a workflow parameter or value output whose own `enum` is a subset, or a conditional choosing between such values. It MUST reject any other expression.
- A reader MUST check every other constraint of a fixed value when the document is read, and of a computed value when the control plane evaluates it, before the unit starts. A node's code receives only values that satisfy its schema.

## Value outputs

`values` maps value-output names, which are identifiers, to schemas of the same profile, without the formats `column`, `column_selector`, `binding` and `secret`.

A plan node's value outputs are expressions over its plan, which derivation compiles with the plan and the unit that runs the node evaluates over its output; an eager node's code returns them. The size measures of every output, such as rows for tables, are available to expressions without being declared ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md), [D63](../architecture/decisions/0063-python-node-sdk.md)).

## Execution properties

| Field | Meaning |
|---|---|
| `grouping: { parameter: <name> }` | The parameter that supplies the node's grouping key, by which the planner may repartition and fan out |
| `order: { parameter: <name> }` | The parameter that supplies the sort key on which the node's result depends; REQUIRED for a node whose result depends on order |
| `seed: <name>` | The parameter that seeds the node's randomness |
| `side_effects: { target: <name> }` | The `binding` parameter naming the external target of the node's side effect |
| `gpu` | `none`, the default, `supported` or `required` |
| `memory_overhead` | Memory the implementation holds outside any engine regardless of its data, such as `1Gi`, which a unit's request adds to its engines' limits |
| `memory_class` | The node type's memory class, as its author tested it under a memory limit at the lowest thread count the runtime gives its engine: `fixed`, `spilling` or `non_spilling`; REQUIRED |

A node with `side_effects` is never served from cache or fused, checks its lease and uses idempotency keys, and in a development run executes only if the run's environment binds its target itself.

Every node type states its memory class, named by what grows with its data: `fixed`, nothing; `spilling`, its disk, while its memory stays near a limit; `non_spilling`, its memory ([D34](../architecture/decisions/0034-capacity-and-size.md), [D82](../architecture/decisions/0082-stated-memory-classes.md)). The planner's estimates start from it and measurements refine them; a code node's memory class is `non_spilling`. A node type declares no other resource quantity; units are sized from stated limits and estimates.

`title`, `description` and `tags` are for display and search only and never affect a node's meaning. `tags` lists distinct identifiers ([Documents](01-documents.md)), under which the palette groups and finds node types; their vocabulary is open.

## Code nodes

A code node runs a file under `code/` written in one of the languages and following an interface of that language: for Python, the interface described below under Python code ([D63](../architecture/decisions/0063-python-node-sdk.md)). A reader derives the node's contract, its inputs, outputs, value outputs and parameter schemas, and whether it is a plan, from the file's signature and annotations by static analysis, without executing it. A workflow therefore gives a code node only its file, its wiring and its parameter values. Annotations MUST be literal and map onto the parameter profile.

A `command` code node declares its contract in the workflow, and that declaration is its interface, since a command has no signature to analyze.

## Python code

Python node types, plugins and code nodes follow one interface ([D63](../architecture/decisions/0063-python-node-sdk.md), [D66](../architecture/decisions/0066-python-node-interface.md)). Every reader reads it from the source text without executing it and holds it to the same rules: the SDK, when it generates a node-type document or derives a plan, and the compiler, when it reads a code node.

```python
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Annotated, Literal

from shadouf.sdk.nodes import ArrowStream, ColumnSelector, Gpu, Grouping, MemoryClass, Minimum, Seed, Value, node


@dataclass(frozen=True)
class Flagged:
    flagged: ArrowStream
    outlier_count: Value[int]


@node(
    version=1, title="Flag outliers", tags=["anomaly"], gpu=Gpu.SUPPORTED, memory_class=MemoryClass.NON_SPILLING
)
def outliers(
    data: ArrowStream,
    *,
    columns: Annotated[Sequence[str], ColumnSelector(of="data")],
    method: Literal["iqr", "zscore", "isolation_forest"] = "iqr",
    threshold: Annotated[float, Minimum(0)] = 1.5,
    group_by: Annotated[Sequence[str], ColumnSelector(of="data"), Grouping()] = [],
    seed: Annotated[int, Seed()] = 0,
) -> Flagged:
    """Flag rows whose values lie far from the rest.

    Args:
        columns: The columns to test.
        threshold: How far a value may lie before it is flagged.
    """
```

This is the code of the node type whose document opens this page, from which the SDK generates that document with the description and parameter descriptions added.

### Functions

A node is a module-level function decorated with the SDK's `node`. Every argument of the decorator MUST be a literal, except `plan`, `gpu` and `memory_class`, each of which MUST be a member of the SDK's enum for it, `Plan`, `Gpu` or `MemoryClass`, such as `MemoryClass.SPILLING`. A reader MUST reject a string in their place and a name that does not resolve to a member of that enum in `shadouf.sdk.nodes`. A member's value is the field's value in the document, such as `spilling`.

| Argument | Field | Stated by |
|---|---|---|
| `plan` | `plan`: `Plan.IBIS` or `Plan.POLARS`; absent for eager code | every node |
| `version` | `version`; REQUIRED | node types only |
| `memory_class` | `memory_class`; REQUIRED | node types only |
| `title`, `tags` | `title`, `tags` | every node |
| `gpu`, `memory_overhead`, `dialects` | the fields of the same names | every node |

A reader reads a file either as node types, as the SDK's generator does for a plugin, or as code nodes, as the compiler does for a project's `code/` folder. Read as node types, the arguments stated by node types only are held to their rules, and a REQUIRED one MUST be present. Read as code nodes, those arguments are ignored, so that the file of a node type reads unchanged as a code node. An argument written as `None` reads as the argument left out. An argument that is present but invalid is reported once, and not also as missing. Where `plan` is present but invalid, a reader MUST NOT check the node's table types or `dialects` against any plan.

The node's `name` is the function's name, and its `description` is the function's docstring without its `Args:` section. Code states no other field: `language` is `python` and `modes` is `[batch]`, and the SDK's generator fills in a node type's `ir_version`, `kind`, `entry_point`, which names the function's module and the function, and `image`. The decorator returns the function unchanged.

### Inputs

The parameters before `*` are the node's inputs, each named after its parameter, and the parameters after `*` are the node's parameters. A reader MUST reject a parameter before `*` that is not annotated with a table type, a table type after `*`, and `*args` or `**kwargs`. Inputs appear in the order written, and each has the port type `tabular`.

| Node | Table type of every input |
|---|---|
| `plan=Plan.IBIS` | `ibis.Table` |
| `plan=Plan.POLARS` | `polars.LazyFrame` |
| Eager | `ArrowStream`, any object that exports an Arrow C stream |

Eager code reads each input's stream at most once: a second read fails. An input annotated `T | None` with the default `None` is `optional`. An input annotated `Sequence[T]` accepts `many` edges, and is also `optional` when its default is `[]`.

### Parameters

A keyword-only parameter's annotation maps onto the parameter profile:

| Annotation | Parameter schema | The code receives |
|---|---|---|
| `str` | `type: string` | `str` |
| `int` | `type: integer` | `int` |
| `float` | `type: number` | `float` |
| `bool` | `type: boolean` | `bool` |
| `datetime.datetime` | `type: string`, `format: date-time` | an aware `datetime` in UTC |
| `datetime.timedelta` | `type: string`, `format: duration` | `timedelta` |
| `datetime.date` | `type: string`, `format: date` | `date` |
| `Literal[...]` of strings, or of integers | `enum` of the members, of their type | the member |
| `Sequence[T]` | `type: array`, `items` mapped from `T` | `list` |
| `Mapping[str, T]` | `type: object`, `additionalProperties` mapped from `T` | `dict` |

A reader MUST reject any other annotation, including unions, enumeration classes, `Literal` members that repeat or are of mixed types, floats or booleans, and classes with fixed fields.

A default MUST be a literal and MUST satisfy the parameter's schema. In a default, every `timedelta` and `date` MUST be built from literal arguments, alone and at any depth in a sequence or a mapping, as in `[timedelta(minutes=90)]`, and MUST NOT be written as text; the sequence or mapping that holds them is written out, without unpacking another, and its keys are literals ([D93](../architecture/decisions/0093-dates-and-durations-in-defaults.md)). A `datetime` MUST NOT stand in a default, so that a `datetime` parameter has none and a sequence or mapping of them MAY only have an empty one. A secret parameter has no default. A parameter without a default is required.

Every number that code states for the document MUST be one that the YAML subset can hold ([YAML subset](02-yaml-subset.md)): an integer within ±(2^53−1), or a finite number. A reader MUST reject any other in `version`, in a `Literal`, in a marker's argument and in a default, inside its lists and mappings included.

No string that code states for the document may hold a surrogate or a noncharacter, which the data model of the IR forbids ([YAML subset](02-yaml-subset.md)), written as an escape or not. A reader MUST reject one in a decorator's argument, in a `Literal`, in a marker's argument, in a default, keys included, and in the parts of the docstring that become a description.

Markers in `Annotated` add constraints and formats, each at most once on a parameter:

| Marker | On | Adds |
|---|---|---|
| `Minimum(n)`, `Maximum(n)` | `int`, `float` | `minimum`, `maximum` |
| `Pattern(p)` | `str` | `pattern` |
| `Column(of=...)` | `str` | `format: column` and `of` |
| `ColumnSelector(of=...)` | `Sequence[str]` | `format: column_selector` and `of` |
| `Binding()` | `str` | `format: binding` |
| `Secret()` | `SecretHandle` | `format: secret` |
| `Title(t)` | any | `title` |

A secret parameter is annotated `Annotated[SecretHandle, Secret()]`, and its code receives a `SecretHandle`, which holds the secret's logical name and never its text: `str()` and formatting raise, and its representation shows neither. In eager code `value()` returns the secret's current value where the node runs; a plan uses the handle itself, which the runtime binds when the plan runs. A reader MUST reject `SecretHandle` without `Secret()`, `Secret()` on any other type, markers other than `Title` beside `Secret()`, and `SecretHandle` in any other annotation, such as a sequence or a value output.

`of` MUST name an input of the same function that is required and accepts a single edge. A column selector's value reaches the code as the list of column names it selects. Constraint markers MAY also annotate the items of a sequence or the values of a mapping; format markers MUST NOT. A parameter's `description` is its entry in the `Args:` section of the function's docstring, written in the Google style.

A parameter that supplies an execution property carries a marker for that role. Each role marker MAY appear at most once in a function:

| Marker | On a parameter that is | Sets |
|---|---|---|
| `Grouping()` | a column or a column selector | `grouping: { parameter: <name> }` |
| `Order()` | a column or a column selector | `order: { parameter: <name> }` |
| `Seed()` | an `int` | `seed: <name>` |
| `SideEffectTarget()` | a binding | `side_effects: { target: <name> }` |

### Outputs

A function returns one table, an output class or `None`:

- A function annotated to return one table has one output, `data`.
- An output class is a dataclass declared with `frozen=True`. Each field annotated with a table type is an output named after the field, and each field annotated `Value[T]` is a value output, with `T` mapped as a parameter's annotation is, without the formats `column`, `column_selector`, `binding` and `secret`. A reader MUST reject a field of any other type, a field annotated `T | None`, a field with a default and a field of a sequence of tables.
- A function returning `None` has no outputs.

A plan returns its plan's table type. Eager code returns, for each table output, any object that exports an Arrow C stream, which the runtime reads once, in no stated order and possibly at the same time as the others.

### Names

A reader resolves the names in decorators and annotations, and the `timedelta` or `date` that builds a default, through the module-level imports of the file, under any alias, including those in the body of a module-level `if TYPE_CHECKING:`, whose `else` it ignores. It recognizes `node`, its enums `Plan`, `Gpu` and `MemoryClass`, the markers, `Value`, `ArrowStream` and `SecretHandle` from `shadouf.sdk.nodes`; `Annotated`, `Literal`, `Sequence` and `Mapping` from `typing`, and `Sequence` and `Mapping` from `collections.abc`; `datetime`, `timedelta` and `date` from `datetime`; `dataclass` from `dataclasses`; the table types of plans from `ibis` and `polars`; and `pyarrow.Table`, `polars.DataFrame` and `pandas.DataFrame`, which it MUST reject on a port.

A type alias, written as a `type` statement, and an output class MAY be defined in the same file or in a module within the same root. The root is the directory on Python's import path: the `src` folder of a plugin package, or the `code/` folder of a project, with which a code node runs on its import path. A module `a.b` is, in the order in which Python looks for it, the package `<root>/a/b/__init__.py`, the file `<root>/a/b.py`, or the directory `<root>/a/b`, a namespace package that binds no names of its own and through which its submodules are reached; and a relative import, where Python allows one, resolves against the package of the file that makes it. An `__init__.py` directly in the root belongs to no module, since Python never imports it, and a reader MUST reject a node defined in it. A reader follows such names from module to module and MUST reject a cycle. A reader MUST reject a name it cannot resolve in this way, a wildcard import, also under a condition, an annotation written as a string, a recognized name bound again in the module, and an alias written as an assignment. Imports without `as` of modules in one top-level package, such as `import shadouf.sdk.nodes` and `import shadouf.nodes.common`, bind that package's name once: Python binds it to the same package each time.

A name that a module binds in any other statement that may not run, or may run only in part, such as another `if`, a `try`, a `with` or a loop, is bound under a condition ([D92](../architecture/decisions/0092-names-bound-under-a-condition.md)). A reader MUST reject such a name in a decorator, an annotation or a default of a node, and in a type alias or an output class that a node uses, also when the module binds it outside the condition as well, with a code that says so. A function decorated with a name that stands for `node` in one of these bindings MUST be reported, never read as a function that is no node. Names that none of these use MAY be bound in any way, and a function that is no node MAY use them anywhere.

### Errors

A reader MUST report every error in a file, not only the first, each with its file, line and column, the function and the parameter or field concerned, a code and a message. Codes are stable and shared by all readers, while each reader words its own messages. Lines and columns count from 1, and a column counts the bytes of the line's UTF-8 encoding. The conformance corpus holds node files under `python/`. Each valid file, read as node types, MUST produce the documents given for it, and read as code nodes, the same contracts without the fields that belong to the document itself (`ir_version`, `kind`, `image` and `entry_point`) and those stated by node types only. Each invalid file, read as code nodes or as node types according to its folder, MUST produce the codes and locations of the errors given for it, sorted by file, line, column, code, function and parameter or field, an absent one first. It gives a syntax error by its code and file only, since parsers place syntax errors differently.
