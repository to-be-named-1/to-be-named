# 63. Python node SDK

Date: 2026-11-04
Applies to: platform.controlPlane, platform.unitRuntime, platform.derivationUnit, platform.maintenanceUnit.probe

## Status

Accepted

Amends [41. IR text form, round-trip and structure](0041-ir-text-form-round-trip-and-structure.md)
Amends [57. Node-type contract](0057-node-type-contract.md)
Amends [60. Code layout and tooling](0060-code-layout-and-tooling.md)
Amended by [66. Python node interface](0066-python-node-interface.md)
Amended by [68. Single reader of Python node code](0068-single-reader-of-python-node-code.md)
Amended by [69. Format types and their implementations](0069-format-types-and-their-implementations.md)
Amended by [70. Connectors and storage kinds](0070-connectors-and-storage-kinds.md)
Amended by [77. SDK dependencies](0077-sdk-dependencies.md)
Amended by [80. Forms of node code](0080-forms-of-node-code.md)
Amended by [97. Reading through open](0097-reading-through-open.md)
Amended by [99. The product's name and the names derived from it](0099-the-products-name-and-the-names-derived-from-it.md)

## Context

[D57](0057-node-type-contract.md) left to the SDK the interface that Python node code follows. The compiler derives a code node's contract from its file by static analysis, without executing it; the SDK generates the node-type documents of built-in node types and plugins; and node code reaches the runtime only through the SDK. Built-in node types follow the same path as plugins ([D57](0057-node-type-contract.md), [D58](0058-behavior-follows-properties.md)), so they cannot be part of the runtime that calls them. Plan nodes never receive data, so their value outputs cannot be values their builders compute. Compiling Ibis expressions needs no DuckDB, and running compiled SQL needs none of Ibis's backends, while Ibis's own DuckDB backend supports only some DuckDB releases.

## Decision

The interface that Python node code follows, how node-type documents are produced from it, where derivation and execution are implemented, where the platform's own plugins live, and which libraries each part needs.

- **Functions.** A Python node type, plugin or code node is a module-level function marked by the SDK's `node` decorator, whose arguments are literals, or for the vocabularies of plans, GPUs and memory classes members of the SDK's enums, and state whether the function returns a plan, `plan=Plan.IBIS` or `plan=Plan.POLARS`, or is eager. The reader of Python node code, a package of its own that the SDK depends on, reads the decorator, the signature and the annotations without executing the code ([D57](0057-node-type-contract.md)), for the SDK and for the compiler alike ([D68](0068-single-reader-of-python-node-code.md)), following type aliases and output classes into modules within the same root ([D66](0066-python-node-interface.md)).
- **Inputs.** A parameter annotated with a table type is an input port named after the parameter: an Ibis table for an Ibis plan, a Polars lazy frame for a Polars plan, and for eager code `ArrowStream`, any object that exports an Arrow C stream, read once ([D80](0080-forms-of-node-code.md)). An input annotated as optional, with `None` as its default, is optional; an input annotated as a sequence accepts several edges ([D66](0066-python-node-interface.md)).
- **Parameters.** Keyword-only parameters, with literal annotations and defaults, are the node's parameters, mapped onto the parameter profile ([D57](0057-node-type-contract.md)): strings, integers, numbers, booleans, lists, `Literal` for an enum, date-times and durations. Constraints and the platform's formats are markers in `Annotated`, such as a minimum, a column or columns of a named input, a binding or a secret.
- **Outputs.** A function that returns one table has one output port, `data`. A function with several outputs returns a class declared with typed fields: fields typed as tables are output ports, and fields typed as values are value outputs.
- **Value outputs.** A plan node's value output is an expression over its plan, an Ibis scalar or a Polars expression, which derivation compiles with the plan and the execution unit evaluates over the node's output once it is computed; an eager node returns the value itself. A DuckDB segment ends at a node with value outputs unless the node's output is stored anyway, while a Polars plan computes a table and its values in one pass. The size measures of every output, such as rows for tables, are available to expressions without a declaration ([D41](0041-ir-text-form-round-trip-and-structure.md), [D69](0069-format-types-and-their-implementations.md)).
- **Documents.** The SDK generates a node type's document from its code and builds its plan on inputs that hold no data, reporting the errors of [D57](0057-node-type-contract.md). Generated documents are marked as generated ([D58](0058-behavior-follows-properties.md)). A node-type document may also be written by hand, as those of SQL and command node types are, and is held to the same checks. For Python node types, CI generates the documents again and fails where one differs from the document committed.
- **Derivation and execution in the SDK.** Building a plan on inputs that hold no data, checking it, compiling it with its value outputs, binding a compiled plan to its inputs, running it and evaluating its values are functions of the SDK. The derivation and execution units call them, and add only what running as a unit needs: the unit specification, the agent, staging, commits and logs. The SDK's testing module calls the same functions, so that a node type's tests build and run it as the platform does, without an agent.
- **Connectors and format types.** The SDK defines the capabilities of connectors ([D70](0070-connectors-and-storage-kinds.md)), and, for each format type, its forms, its modes of reading and writing and the capabilities of its implementations ([D18](0018-format-types-plugin-implementations-and-bindings.md), [D69](0069-format-types-and-their-implementations.md)). Units call connectors and implementations through it.
- **The platform's plugins.** The node types, connectors and format implementations that the platform publishes live in three packages, one for each of those kinds of plugin ([D18](0018-format-types-plugin-implementations-and-bindings.md)), each depending only on the SDK and installed in the platform's base image as a plugin would be; the descriptors of the platform's format types live in the SDK ([D79](0079-sdk-modules.md)). The runtime reaches plugin code only through what refers to it: a node-type document's entry point, the connector of a dataset's storage kind, or the implementation a dataset version is bound to ([D18](0018-format-types-plugin-implementations-and-bindings.md), [D70](0070-connectors-and-storage-kinds.md)). None of these packages imports another or the runtime's, nor the runtime's any of them, and the linter checks it.
- **Dependencies.** The SDK depends on Arrow, DuckDB, Polars, cloudpickle and numpy, with Ibis as an optional extra ([D77](0077-sdk-dependencies.md)). Derivation needs Ibis and its SQL compiler, and DuckDB to bind compiled queries ([D57](0057-node-type-contract.md)); execution needs DuckDB, Arrow and Polars but none of Ibis's backends; serialized Polars plans need cloudpickle wherever they are written or read. Images pin exact versions. The base image ships the DuckDB release the runtime is measured and tested on and the Ibis release it compiles with; eager code that needs Ibis's own DuckDB backend on a release the pinned Ibis does not support names its own image ([D57](0057-node-type-contract.md)). The runtime's own code uses only DuckDB interfaces present in every release an image may pin, except DuckDB's source class for Arrow streams, which it uses where a release has it and replaces with a plain stream elsewhere ([D97](0097-reading-through-open.md)).
- **Amends.** [D41](0041-ir-text-form-round-trip-and-structure.md): a plan node's value outputs are expressions over its plan, and every output's size measures are available to expressions. [D57](0057-node-type-contract.md): value outputs of plan nodes, the interface that Python code files follow, and hand-written node-type documents held to the same checks. [D60](0060-code-layout-and-tooling.md): the workspace gains three packages, for the node types, connectors and format implementations the platform publishes, and the SDK implements derivation and execution.

## Consequences

- Authors of plugins and code nodes test against the platform's own derivation and execution without installing the runtime.
- Upgrading Ibis changes the base image and therefore produces new versions of the platform's node types ([D27](0027-ibis-for-relational-node-definitions.md)).
- A Python node type's code and its document cannot drift apart unnoticed.

## Rejected alternatives

- Classes, or functions found by a naming convention. A decorator states plan or eager where a static reader finds it, and lets a module hold helper functions.
- The platform's node types inside the runtime's package. They would ship with the runtime rather than as versioned node types, and could reach the runtime's internals, which a plugin cannot.
- Connectors and format implementations in the package of node types. Each kind of plugin has its own contract, callers and conformance tests, and node types never depend on implementations of format types ([D18](0018-format-types-plugin-implementations-and-bindings.md)).
- A package per node type. Packaging and distribution are open ([S26]({workspace}/documentation#7.25)), and one package versions its node types together with the base image that holds them.
- Value outputs only for eager nodes. A metric over a plan's output would need an eager node holding the data in memory.
- Derivation and execution implemented in the runtime, with the testing module depending on it or copying it. Authors would install the runtime to test their nodes, or tests would pass where the platform fails.
- Only generated node-type documents. SQL and command node types have no signature to generate them from.

## Follow-ups

- How expressions name the size measures of outputs, with the expression environment (design agenda).
- How a connector is referenced and loaded, with plugin identity and distribution ([S26]({workspace}/documentation#7.25)) and the plugin documents ([D18](0018-format-types-plugin-implementations-and-bindings.md)).
- What gives a format implementation a new version, and which image it ships in: datasets stay on the implementation version they are bound to until upgraded ([D18](0018-format-types-plugin-implementations-and-bindings.md)), so an image shared with other plugins would release new implementation versions for changes that are not theirs.
