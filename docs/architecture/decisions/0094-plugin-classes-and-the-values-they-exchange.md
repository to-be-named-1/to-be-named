# 94. Plugin classes and the values they exchange

Date: 2026-12-25
Applies to: platform.controlPlane, platform.unitRuntime, platform.maintenanceUnit.probe

## Status

Accepted

Amends [18. Format types, plugin implementations and bindings](0018-format-types-plugin-implementations-and-bindings.md)
Amends [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)
Amends [68. Single reader of Python node code](0068-single-reader-of-python-node-code.md)
Amends [69. Format types and their implementations](0069-format-types-and-their-implementations.md)
Amends [70. Connectors and storage kinds](0070-connectors-and-storage-kinds.md)
Amends [79. SDK modules](0079-sdk-modules.md)
Amends [84. Resource limits and exhaustion](0084-resource-limits-and-exhaustion.md)
Amends [86. Memory and CPU of a unit](0086-memory-and-cpu-of-a-unit.md)
Amended by [99. The product's name and the names derived from it](0099-the-products-name-and-the-names-derived-from-it.md)

## Context

[D69](0069-format-types-and-their-implementations.md) makes each plugin one class whose capabilities are small protocols of the SDK, has the SDK's generator write the documents of format types from descriptor classes and those of implementations and connectors from literal attributes of their classes, and lets every function receive its implementation's settings. [D79](0079-sdk-modules.md) places locations, files and items in `shadouf.sdk.storage`, the descriptors' base in `shadouf.sdk.formats` and the protocols in `shadouf.sdk.implementations`. Neither says what a descriptor holds, which values pass between the runtime and a plugin, or how a function's parameters can grow. [D86](0086-memory-and-cpu-of-a-unit.md) gives a budget to each call of `open` and `encode` only. Node types are immutable once published, their image included ([D57](0057-node-type-contract.md)); nothing says the same of format types, implementations and connectors.

Measured with Python 3.14 and pyright 1.1.414: a keyword parameter added to a function breaks every implementation written before it, at run time and in the type checker, while a field added to a request object breaks none. Measured with pyarrow 26.0.1 on 5 and 20 million rows: reading a Parquet table whole took 577.5 and 1,970.0 MiB, a CSV file 856.5 and 3,344.1 MiB, and a footer 0.2 MiB, so functions other than `open` and `encode` also read beyond any fixed allowance.

## Decision

What a format type's descriptor holds, the values that pass between the runtime and plugins, how functions receive them, and which versions of a plugin may change.

- **Descriptors.** A format type is described by a subclass of the SDK's `FormatType` with literal class attributes, its description taken from its docstring; it is never instantiated. Its named parts, such as roles, links, item forms and size measures, are module-level objects that carry their names and compare by value, and the descriptor lists them; bytes is one size measure the SDK defines for every type. The platform's vocabularies, such as hubs, counts and kinds of preview, are enumerations. The contract schema is a dictionary literal. Nothing is checked when a class is defined: the generator refuses duplicate names, and the documents it writes are tested against the conformance corpus, a type without a hub included.
- **Documents from classes.** The SDK's generator writes the documents of format types, implementations and connectors by importing their classes, never through the reader of node code ([D68](0068-single-reader-of-python-node-code.md)).
- **Locations, files and items.** A location is a storage kind and an address held as a generic mapping; each connector converts it into typed address classes of its own at its boundary, and implementations never build addresses. A file is its location, size, revision and checksums keyed by algorithm ([D81](0081-file-revisions-and-read-checks.md)). An item stored as files holds its key, its files by role and its partition values; an item of a category without roles holds its key, its location and its partition values ([D70](0070-connectors-and-storage-kinds.md)). These values are immutable and compare by value. The runtime records files only from its own storage layer and listings, never from what a plugin returns.
- **Contracts.** A contract passes through every interface as one value: its format type and its content as immutable JSON. A format type's module may offer a typed view built from it and written back to it, such as the schema of tables, tested against the type's contract corpus. Contracts are equal when their canonical forms are ([D72](0072-contracts-probes-and-drift.md)), never by a view's equality.
- **Settings.** An implementation's settings are an instance of its frozen settings class, named once on the implementation; the loader checks every capability against that class, and the document's settings are generated from it. A connection's settings follow the same rule.
- **Requests.** Each function of an implementation receives one immutable request object of named fields, defined in `shadouf.sdk.implementations` ([D99](0099-the-products-name-and-the-names-derived-from-it.md)), so that a field added to it later breaks no implementation.
- **Budgets.** Every function of an implementation receives a budget of memory and threads. The calls that read one input share one budget, and those that write one output another, one call at a time for each; a call may read its files in parallel. The budget's type is defined in `shadouf.sdk.budgets`, and the type that `budget()` returns extends it with its spill fields ([D84](0084-resource-limits-and-exhaustion.md)).
- **Versions.** A published version of a format type, an implementation or a connector is immutable, as a node type's is ([D57](0057-node-type-contract.md)), its image included where it has one; any change, a newer SDK among them, produces a new version. A dataset pins its implementation's version ([D18](0018-format-types-plugin-implementations-and-bindings.md)), while the version of a connector is chosen by administrators for each storage kind and takes effect for every dataset of that kind at once; it never enters a cache key, since a connector does not change what is read ([D81](0081-file-revisions-and-read-checks.md)).
- **Amends.** [D18](0018-format-types-plugin-implementations-and-bindings.md): implementations' and connectors' documents are generated from their classes; a published version of a plugin is immutable. [D65](0065-unit-specification-and-agent-unit-contract.md) and [D84](0084-resource-limits-and-exhaustion.md): a unit's request and execution part count a budget for each input's reads and each output's writes, and the execution part names each connector at its version. [D68](0068-single-reader-of-python-node-code.md): plugin documents are not read through the reader of node code. [D70](0070-connectors-and-storage-kinds.md): administrators choose the version of each connector they allow. [D69](0069-format-types-and-their-implementations.md): descriptors, values, settings, requests and versions as above. [D79](0079-sdk-modules.md): `shadouf.sdk.budgets` holds the budget's type, and `shadouf.sdk.implementations` the request objects. [D86](0086-memory-and-cpu-of-a-unit.md): every function of an implementation is bounded by the budget it receives.

## Consequences

- A function gains a parameter without a change to any implementation, and a type checker holds every implementation to its request's fields.
- Generic code compares, hashes and passes contracts of every format type without the type's classes; only code that reads a contract's fields uses a typed view.
- A unit runs each implementation and connector version with the SDK it was published with, so moving an implementation to a newer SDK is an explicit upgrade of its dataset's binding ([D18](0018-format-types-plugin-implementations-and-bindings.md)).
- Every read and write of a unit is counted in its managed memory, describe functions included.

## Rejected alternatives

- Keyword parameters on each function. A parameter added later breaks every implementation written before it.
- Typed contract classes passed directly. Every type, a third party's included, would ship a class, and the runtime would look one up for every type it handles; a type checker still cannot hold one class to one contract class across its capabilities.
- Contracts as plain JSON only. Every tabular implementation would read columns by string keys.
- Settings as a mapping beside a schema written as a literal. Each setting's name would be written twice.
- Budgets for `open` and `encode` only. A full read by another function exceeds any allowance that does not count it.
- Connector versions pinned by each dataset. A fix, such as to how credentials are handled, would wait for every binding's upgrade, while no result depends on the connector's version.
- Plugin documents read by the reader of node code. The classes are imported wherever they run, and the reader would need a mapping of annotations of its own for them.

## Follow-ups

- How the generator writes a document's settings from a settings class, where plugins get the markers of the parameter profile, and the field by which an implementation names its native item form ([D98](0098-roles-and-item-forms-of-format-types.md)).
