# 69. Format types and their implementations

Date: 2026-11-28
Applies to: platform.webApp, platform.controlPlane, platform.unitRuntime, platform.maintenanceUnit.probe

## Status

Accepted

Amends [4. Datasets as first-class objects](0004-datasets-as-first-class-objects.md)
Amends [17. Dataset families and first-release scope](0017-dataset-families-and-first-release-scope.md)
Amends [18. Format types, plugin implementations and bindings](0018-format-types-plugin-implementations-and-bindings.md)
Amends [23. Artifact storage layout](0023-artifact-storage-layout.md)
Amends [34. Capacity and size](0034-capacity-and-size.md)
Amends [60. Code layout and tooling](0060-code-layout-and-tooling.md)
Amends [63. Python node SDK](0063-python-node-sdk.md)

## Context

[D17](0017-dataset-families-and-first-release-scope.md) groups datasets into families and gives each family one interface; [D18](0018-format-types-plugin-implementations-and-bindings.md) makes a data format a type that the platform defines and plugins implement, binds every dataset to one implementation, and lets nodes declare types, never plugins. The platform serves six families, from tables to genomic file groups and models, so nothing in the structure can presuppose tables, single files or one engine. Whatever node code receives or produces must be fixed by the type, since a node works with any implementation of it. Reading and writing a format are one body of knowledge. DuckDB and Polars read some encodings themselves, choosing which parts to read, and write some themselves, while other data can only be read and written by code that knows its format. The control plane runs no plugin code ([D21](0021-architecture-planes.md)), yet checks bindings, contracts and ports.

## Decision

What a format type declares, what its implementations provide and may do, how both are described to the platform, and the form they take in Python. The normative detail is in the IR specification, `docs/ir/04-format-types-and-connectors.md`.

- **Items and roles.** An item is one logical file, the smallest unit validated, previewed and traced on its own. A format type declares the roles that the physical files of an item play, each with a name, a kind (primary, index or sidecar), whether it is required and how many files fill it, and the links between items of one dataset, such as the two reads of a pair. An implementation maps filename patterns keyed by the item onto the roles, the key being a file's stem or a directory, and may add roles of its own, on which no node can depend. Roles apply to data stored as files.
- **Contract schema.** A format type declares in JSON Schema what the contract of one of its datasets may state, how changes to such a contract are classified ([D72](0072-contracts-probes-and-drift.md)), and the size measures its implementations report: bytes, and measures of its own, such as rows or reads.
- **Forms.** A format type declares the forms in which node code receives and returns its data, for each language. Every type stored as files has the item form, an item with one reference per role. A type may add richer forms, and then names a hub, the in-memory representation that every form converts through and that nodes sharing a unit hand on. An item form fixes its encoding: where the stored encoding differs, the runtime converts through the hub, and a type without a hub offers item forms in its own encodings only. A node whose port needs a form that its format type does not offer in the node's language is an error at compile time.
- **Reading and writing.** An implementation hands data to the runtime in place, as an address of a kind some engine reads itself, or delivered, as data it has read. It writes either by encoding data itself, from the hub or from an item form, or by describing an encoding that an engine writes itself, with the options the engine is to use. Which engine reads or writes is the runtime's choice ([D70](0070-connectors-and-storage-kinds.md), [D74](0074-reading-and-writing-tabular-data.md)).
- **Functions.** An implementation provides `validate`, which checks that items are well formed and meet a declared contract, and `metadata`, which reports the size measures, the observed contract and statistics. It may provide `open`, which reads; `encode`, which writes; `preview`, which returns structured data of a kind the type declares from the platform's vocabulary of kinds; `profile`; `compare`, which judges two items equivalent or different; `canonicalize`; and `splits`, which divides an item into ranges no larger than the planner's target. Functions work on items, with one pass over each artifact for what spans its items: links, consistency and totals. Without `open`, the runtime reads the item form from the roles of the items that the manifest or, for external data, discovery lists, and engines read the data in place where they read its encoding; without `encode` or an encoding that engines write, an output must arrive as an item form in the implementation's encoding, and an output that reaches publication in a richer form can be bound only to a dataset whose implementation provides one of them.
- **Settings.** An implementation declares the settings it takes, in the parameter profile ([D57](0057-node-type-contract.md)), and a dataset's declaration gives their values. Every function receives them. A setting that changes what is read is part of the identity of the input it reads ([D8](0008-cache-keying.md)); a setting that changes only how data is written is not.
- **Stored format.** A dataset's stored format is the implementation it is bound to, chosen by its owner when the dataset is created among those allowed for its type and storage target ([D18](0018-format-types-plugin-implementations-and-bindings.md)). Writes never choose an encoding of their own.
- **Boundary.** An implementation reads and writes only through the access the runtime gives it, writes only at locations the runtime assigns, uses the credentials it is given and never obtains others, and commits nothing.
- **Plugin documents.** Format types, format implementations and connectors are described by IR documents of kinds `format_type`, `format_implementation` and `connector`, beside `node_type` ([D57](0057-node-type-contract.md)). An implementation's or connector's document names its class as `module:Class`. The SDK's generator writes the documents of implementations and connectors from literal attributes of their classes, and CI generates them again and fails where one differs from the document committed. The control plane reads the documents and never the classes.
- **Python form.** Each plugin is one class. Each capability is a small protocol in the SDK, which the class lists among its bases, so that a type checker holds each method to its protocol and a missing method fails when the class is instantiated; test doubles may match a protocol without inheriting it. The loader checks a class against the capabilities its document lists. Errors carry stable codes from one vocabulary, each mapped to a failure class ([D64](0064-agent-protocol.md)); `validate` returns its findings rather than raising them.
- **Conformance.** A format type's suite reads back, through every implementation, what each writer wrote, besides the cases of [D18](0018-format-types-plugin-implementations-and-bindings.md). The SDK's testing module runs the suites and offers a storage connector over a local folder and credential providers that rotate and expire, so that plugins are tested without a store.
- **Amends.** [D4](0004-datasets-as-first-class-objects.md): uploads are validated by their format implementation. [D17](0017-dataset-families-and-first-release-scope.md): families are implemented by format implementations of their format types; the item model belongs to the type and the filename patterns to the implementation, and access consists of reading and writing. [D18](0018-format-types-plugin-implementations-and-bindings.md): a type is named by an identifier ([D56](0056-ir-documents-and-identifiers.md)); plugin documents describe types, implementations and connectors, and the word manifest names only the artifact manifest ([D23](0023-artifact-storage-layout.md)); the type declares roles and links; implementations encode; the boundary above. [D23](0023-artifact-storage-layout.md) and [D34](0034-capacity-and-size.md): manifests record each file's roles, the artifact's contract, and bytes with the format type's size measures per partition, in place of row counts. [D60](0060-code-layout-and-tooling.md): `families` holds the platform's format implementations. [D63](0063-python-node-sdk.md): for each format type, the SDK defines its forms, its modes of reading and writing and the capabilities of its implementations.

## Consequences

- A node works with any implementation of its type, since every form it receives or returns is the type's.
- Adding an encoding adds an implementation; adding a format type adds documents and an SDK module, and touches the runtime only where the type names a hub it has no handler for.
- The control plane checks bindings, settings and roles from documents, without running plugin code ([D21](0021-architecture-planes.md)).
- Files named in a way no implementation's patterns expect can still be read, through an override in the dataset's declaration ([D70](0070-connectors-and-storage-kinds.md)).

## Rejected alternatives

- Roles declared by implementations alone. Nodes are written against types, and could not address an item's files by role.
- Items that are always single files. An alignment with its index, or a directory of shards, is one logical file in several physical files.
- One interface for each kind of plugin, with optional functions that report themselves unsupported. Every class would claim every capability, and its document could disagree with its code.
- Abstract base classes as the only form of a capability. Protocols listed among a class's bases check and enforce the same, and let test doubles match without inheriting.
- Descriptions of plugins outside the IR. A second schema, validator and corpus would stand beside those of the IR ([D67](0067-shared-ir-schema-package.md), [D68](0068-single-reader-of-python-node-code.md)).
- An encoding chosen by each write. A dataset's versions and partitions would need different readers, against its single binding ([D18](0018-format-types-plugin-implementations-and-bindings.md)).
- Encoding and decoding left to the runtime for every type. The platform core would interpret formats ([D17](0017-dataset-families-and-first-release-scope.md)).
- Forms that state whether a node receives one item or a whole slice. How work is divided is a property of processing ([D13](0013-partitioning-intervals-and-dataset-ownership.md), [D25](0025-processing-engines-and-runtimes.md), [D46](0046-control-flow-constructs.md)) and of the node, not of the data.

## Follow-ups

- Who decides that items are sharded, many items to a file ([CORE 6.18]({workspace}/documentation#3)).
- How the items that a link relates are recognized among a dataset's items.
- What a range of an item is, for each format type.
- Compatibility between versions of a format type.
- How Python annotations map onto each type's forms, which the IR specification states for tables only (`docs/ir/03-node-types.md`).
- The tolerance of `compare`, with verification ([D7](0007-reproducibility-guarantee.md)).
- How node code hands back outputs of a type without a hub, in detail.
- Letting an artifact record the implementation that wrote it, beyond one binding for each dataset.
