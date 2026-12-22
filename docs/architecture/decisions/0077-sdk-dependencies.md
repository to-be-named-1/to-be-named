# 77. SDK dependencies

Date: 2026-12-03
Applies to: platform.unitRuntime, platform.derivationUnit, platform.maintenanceUnit.probe

## Status

Accepted

Amends [63. Python node SDK](0063-python-node-sdk.md)
Amended by [80. Forms of node code](0080-forms-of-node-code.md)

## Context

[D63](0063-python-node-sdk.md) made Arrow the SDK's dependency and Ibis and Polars optional extras, and placed derivation and execution in the SDK, whose testing module calls the same functions. Execution needs DuckDB, Arrow and Polars: DuckDB runs every compiled Ibis and SQL plan in process, reads data that a Polars segment cannot read itself and holds an input scanned twice in a temporary table ([D70](0070-connectors-and-storage-kinds.md), [D74](0074-reading-and-writing-tabular-data.md)); Polars runs Polars plans, whose serialized form needs cloudpickle wherever it is read. The conformance suites of format types and connectors write and read through both engines ([D69](0069-format-types-and-their-implementations.md), [D70](0070-connectors-and-storage-kinds.md), [D74](0074-reading-and-writing-tabular-data.md)). [D68](0068-single-reader-of-python-node-code.md) rejected optional dependencies that every author and plugin package would need for what testing node code always needs. Derivation and execution use the node type's own image, whose base already holds what execution needs ([D57](0057-node-type-contract.md), [D63](0063-python-node-sdk.md)).

## Decision

Which libraries the SDK requires, and which are optional.

- **Dependencies.** The SDK depends on Arrow, DuckDB and Polars, which execution and its testing module need, on cloudpickle, which writes and reads serialized Polars plans and the Python functions of Ibis plans, and on numpy, which DuckDB needs to register any Python function, in execution and in tests alike ([D57](0057-node-type-contract.md)). Ibis remains an optional extra: only Ibis plans and SQL node types need it, to build and compile their plans ([D57](0057-node-type-contract.md)), and execution needs none of Ibis's backends. Node code that uses pandas brings pandas itself, since eager code receives its tables as Arrow C streams ([D80](0080-forms-of-node-code.md)).
- **Versions.** The SDK accepts every release of DuckDB and Polars whose interfaces its code uses, and images pin exact versions ([D63](0063-python-node-sdk.md)).
- **Amends.** [D63](0063-python-node-sdk.md): DuckDB, Polars, cloudpickle and numpy are dependencies of the SDK, and Ibis alone is an optional extra.

## Consequences

- An author or plugin installs the SDK, adding Ibis only to write Ibis or SQL plans, and its tests run as the platform runs them.
- Environments that only read contracts or generate documents install DuckDB and Polars without running them.
- A library that node code brings and that pins other releases of DuckDB or Polars conflicts with the SDK, as it would with the base image.

## Rejected alternatives

- DuckDB as an optional extra, or within the Ibis extra. Every test that runs a node needs execution, which reads through DuckDB for any kind of plan.
- Polars as an optional extra. Execution needs it, and the conformance suites write through it.
