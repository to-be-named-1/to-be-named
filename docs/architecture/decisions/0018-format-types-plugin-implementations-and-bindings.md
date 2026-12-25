# 18. Format types, plugin implementations and bindings

Date: 2026-10-11
Applies to: platform.controlPlane, platform.unitRuntime, tenantAdmin

## Status

Accepted

Amended by [49. Source probes](0049-source-probes.md)
Amended by [62. Source reads and publication](0062-source-reads-and-publication.md)
Amended by [69. Format types and their implementations](0069-format-types-and-their-implementations.md)
Amended by [70. Connectors and storage kinds](0070-connectors-and-storage-kinds.md)
Amended by [85. Reading and writing through implementations](0085-reading-and-writing-through-implementations.md)
Amended by [94. Plugin classes and the values they exchange](0094-plugin-classes-and-the-values-they-exchange.md)
Amended by [96. Describing data and observing contracts](0096-describing-data-and-observing-contracts.md)
Amended by [98. Roles and item forms of format types](0098-roles-and-item-forms-of-format-types.md)

## Decision

A data format is a **type** defined once, by the platform or by a third party that publishes it in a bundle with an implementation ([D69](0069-format-types-and-their-implementations.md)); plugins are **implementations** of a type. Every dataset is bound to exactly one pinned implementation. Several implementations and versions of a type may coexist in the architecture, but by policy a project uses one per type unless an administrator allows more.

- **Plugin kinds.** Three kinds of plugin exist, all of which may come from third parties: **format implementations**, which describe, read and write data of a format type ([D69](0069-format-types-and-their-implementations.md)); **node plugins**, which describe what is done to it, deliveries to target systems included as nodes with side effects; and **connectors**, which reach storage kinds, such as object stores, filesystems, databases, warehouses, catalogs and services, for managed storage targets and external sources alike, and which probe and execution units call and derivation never does ([D70](0070-connectors-and-storage-kinds.md), [D62](0062-source-reads-and-publication.md)).
- **Type.** An identifier with a specification version, such as `bam` v1, names qualified by a publisher being left to plugin identity ([S26]({workspace}/documentation#7.25)), reusing established vocabularies such as the EDAM format ontology where they exist. The type owns its **items**, with the item forms that give their files and the links between them ([D98](0098-roles-and-item-forms-of-format-types.md)); the **contract schema** (what a contract for this format may state, how changes to it are classified, and the size measures its implementations report); the **forms** in which node code receives and returns its data, with their hub; and a **conformance suite** of files that must validate, files that must fail, and pairs a comparator must judge equivalent or different.
- **Plugin documents.** A plugin is described by its plugin document ([D69](0069-format-types-and-their-implementations.md)): its identity and version, the type and type version it implements, its pinned runtime image; a published version of a plugin is immutable, its image included ([D94](0094-plugin-classes-and-the-values-they-exchange.md)), its filename patterns for every role its stored files play ([D98](0098-roles-and-item-forms-of-format-types.md)), its settings, and which optional capabilities it provides — including splittability. A connector's document names the storage kinds it serves ([D70](0070-connectors-and-storage-kinds.md)).
- **Functions.** A format implementation implements `describe`, which is required ([D96](0096-describing-data-and-observing-contracts.md)), `open`, which reads and is required where its type names a hub ([D85](0085-reading-and-writing-through-implementations.md)), and optionally `profile`, `preview`, `compare`, `canonicalize`, `encode`, which writes, and `splits`. An implementation providing only the required functions is fully usable; absent capabilities degrade to file listings, byte-level comparison, input-addressed caching, whole-file processing, and outputs that arrive in the implementation's own encoding ([D69](0069-format-types-and-their-implementations.md)). The unit runtime reads a dataset, managed or external, and writes a managed one, through the connector of its storage kind and the implementation it is bound to ([D62](0062-source-reads-and-publication.md), [D70](0070-connectors-and-storage-kinds.md)).
- **Boundaries.** A format implementation receives items and returns structured results. It does not define contract schemas or forms, access the catalog or other datasets, or render interface elements; it reads and writes only through the access the runtime gives it, writes only at locations the runtime assigns, never receives a credential and never obtains one, and commits nothing ([D69](0069-format-types-and-their-implementations.md)). Previews are returned as structured data of a kind the type declares from the platform's vocabulary and drawn by the platform.
- **Nodes.** Node ports declare types, never plugins. A node therefore works with any dataset of the declared type regardless of which implementation validated it.
- **Binding.** Each dataset is bound to one implementation at an exact version, recorded on every dataset version. Changing the implementation is an explicit migration that revalidates the dataset. A dataset shared with another project is read using its own binding, whose pinned image remains available.
- **Policy.** Administrators set the allowed implementations per type at organization or project level, defaulting to exactly one, and the allowed connectors per storage kind ([D70](0070-connectors-and-storage-kinds.md)). A new dataset binds automatically to the approved implementation, so its owner chooses only where several are allowed for its type and storage target ([D69](0069-format-types-and-their-implementations.md)). Additional implementations may be allowed for vendor transitions or partner-supplied data.
- **Conformance.** A plugin must pass the type's conformance suite to claim the type. The suite bounds how far implementations may disagree about validity and equivalence; they may still differ in performance, preview quality and additional statistics.
- **Upgrades.** Upgrading a binding to a newer plugin version is explicit but inexpensive: a bulk action revalidates the selected datasets and reports any whose outcome would change before the switch is committed.
- **Later.** Taking presentation capabilities (preview, profile) from a different implementation than the semantic ones (contract, validation, comparison, hashing) is excluded from the first release.
- **Probes.** A connector may implement `probe`, which returns an external source's current version or position without reading its data ([D49](0049-source-probes.md)), and `discover`, which names the items that form the source. The source's contract is read by its implementation's `describe` ([D96](0096-describing-data-and-observing-contracts.md)), and its data is read through that implementation ([D69](0069-format-types-and-their-implementations.md)); the responses of a service are interpreted by its implementation like any other data ([D70](0070-connectors-and-storage-kinds.md)).

## Follow-ups

- Taking presentation and semantic capabilities from different plugin implementations.
