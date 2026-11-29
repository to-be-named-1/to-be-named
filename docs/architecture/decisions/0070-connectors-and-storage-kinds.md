# 70. Connectors and storage kinds

Date: 2026-11-28
Applies to: platform.controlPlane, platform.database, platform.agent, platform.unitRuntime, platform.maintenanceUnit.probe, platform.maintenanceUnit.publication

## Status

Accepted

Amends [18. Format types, plugin implementations and bindings](0018-format-types-plugin-implementations-and-bindings.md)
Amends [62. Source reads and publication](0062-source-reads-and-publication.md)
Amends [63. Python node SDK](0063-python-node-sdk.md)
Amends [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)

## Context

[D62](0062-source-reads-and-publication.md) gave connectors to source systems a reader interface, while managed datasets live on storage targets that may be platform storage, a customer's bucket, a lakehouse table or a warehouse ([D4](0004-datasets-as-first-class-objects.md)). Reaching a system and interpreting what it holds are separate bodies of knowledge, and a format such as Parquet is read alike from a managed dataset and from a customer's files ([D69](0069-format-types-and-their-implementations.md)). For managed data the catalog says which files form a version ([D42](0042-catalog-persistence.md)); for external data only the source can. [D65](0065-unit-specification-and-agent-unit-contract.md) narrows each attempt's credentials to its paths by the storage's own mechanism and refreshes them while the attempt runs, but filesystems, including those of HPC clusters ([D22](0022-deployment-topologies.md)), have no credentials narrowed to a path, and engines that read files themselves take a credential once per scan. DuckDB reads Parquet, Iceberg and Delta tables and Postgres tables itself, choosing what to read, and Polars reads Parquet, Iceberg and Delta tables itself, but reads databases only by running a given query whole.

## Decision

What a connector is and does, how it is composed with format implementations, what readers and writers receive, how storage kinds are described, and how access to storage is narrowed and kept current.

- **Connectors serve storage kinds.** A connector is a plugin for one or more storage kinds: object stores, filesystems, databases, warehouses, catalogs or services. It serves managed storage targets and external sources alike, for reading and for writing. The storage kinds form one vocabulary, shared with the address kinds of data read in place ([D69](0069-format-types-and-their-implementations.md)).
- **Three layers.** A connector's primitives list, read and write at locations, and turn a current credential into what an engine needs to read or write in place. Its source and target operations are `discover`, which names the items that form an external source from a listing, the declaration's path template and the implementation's role patterns, and reads no data; `probe`, which returns the source's position ([D49](0049-source-probes.md)); and `commit_target`, which performs a storage target's own commit ([D55](0055-commits-to-table-format-storage-targets.md)). Only the format implementation interprets data ([D69](0069-format-types-and-their-implementations.md)), and a source's contract is read by the implementation's `metadata`. A connector to a source whose data has no stored representation, such as a service, also delivers that data and states its contract.
- **Composition.** Where data has a stored representation, as files or tables, the storage kind's connector reaches it and the implementation the dataset is bound to interprets it; one implementation serves managed and external data alike. The platform publishes connectors for its own storage kinds as ordinary plugins, among them connectors for files on object stores and filesystems.
- **Authority.** For a managed dataset, the manifest says which items a version holds; a connector writes only at locations the runtime assigns, and the platform commits. For an external dataset, `discover` and `probe` say which items are read and at which position, and the platform never writes it.
- **Declarations and pairing.** Every dataset records its storage kind and its implementation. An external dataset's declaration names its location by a logical name bound per environment ([D41](0041-ir-text-form-round-trip-and-structure.md)), its connection, its implementation with its settings, its path template and ignore list, and any overrides of the implementation's role patterns. The compiler checks that the implementation represents data in a storage kind the connector reaches. Administrators allow connectors for each storage kind, as they allow implementations ([D18](0018-format-types-plugin-implementations-and-bindings.md)).
- **Files that match nothing.** Files of an external source that match no role, lie outside the path template or form an item that lacks a required role are reported with the probe's result, by count and the first paths, and are left out of the position; the read proceeds. A source in which no item matched is reported as such. A declaration may ask for such files to fail the read instead.
- **What readers and writers receive.** `open` receives the items, each with its key and a location for each role and, for managed data, its entries in the manifest; the contract; the implementation's settings; access through the connector's primitives; and, where the runtime negotiates them, a selection and a range. `encode` receives a value in the type's hub or items in a form of the type; the contract and the settings; write access to the locations the runtime assigned; partition values; and item keys. It returns the items it wrote.
- **Partition values.** Where a node's partition dependency and the run's interval fix the output's partition, the runtime stamps every item written ([D13](0013-partitioning-intervals-and-dataset-ownership.md)). Otherwise the values come from the data, from partition key columns for tabular data, and the output is split among partitions; a dataset's owner may instead confine an output to the run's target partitions, with rows outside them reported or refused as the owner chooses. For other types, node code gives each item its partition values. An item that nothing places in a partition is an error.
- **Item keys.** Node code gives the key of each item it returns in an item form; a node that maps one item to one item keeps the input's key; the implementation generates keys where nodes never address items. Keys are unique within an artifact, and an item with the key of an item in an earlier version replaces it in its partition.
- **Locations.** A location is a storage kind and an address whose schema the kind's connector declares, such as a bucket and a key, a root and a path, or a database, schema and table. Keys are paths, and a location becomes a string only where an engine needs one.
- **Storage kinds declare.** For each storage kind its connector declares the address schema, how firmly a position pins what it holds (object versions, entity tags, modification times and sizes, snapshots, or nothing), how access is narrowed, which engines read it in place, and whether it refuses to overwrite on request.
- **Engines read in place where they can.** Each segment's engine reads data in place where it reads the address kind itself. Otherwise DuckDB reads it and hands Arrow to the segment, passing the columns the segment needs and those of its predicates whose semantics are identical in both engines; the receiving engine applies the whole predicate again.
- **Narrowing access.** Access is narrowed to a scope's paths by tokens, such as session policies, access boundaries and signatures, or by what the backend mounts into the unit, read-only for inputs and writable for assigned locations. A storage kind whose access neither narrows serves only as an external source read through a connection.
- **Credentials.** Connectors receive credential providers, which return a credential's current value whenever asked: for storage scopes, the credentials the agent mints and refreshes; for other systems, the secrets it resolves ([D65](0065-unit-specification-and-agent-unit-contract.md)). A connection is its settings and the providers of its secrets. Connectors never mint credentials. Engines receive credential sources they refresh themselves, where they accept them; where an engine cannot take a new credential during a scan, the credential lasts the unit's remaining deadline ([D57](0057-node-type-contract.md)), within the issuer's limits, and beyond those limits the input is delivered or the planner divides the work. The libraries connectors use accept such providers and read in requests of bounded size.
- **Writing.** The runtime assigns every location written; a connector writes nowhere else and, where the storage kind can refuse to overwrite, asks it to.
- **Item forms on disk or in place.** An item form gives node code either paths on the unit's disk, copied when first used where the language allows, or locations with access to read them in place. Command-line tools receive paths. The unit's ephemeral disk includes the copies, sized from the manifest ([D34](0034-capacity-and-size.md)).
- **Positions on filesystems.** A position over files on a filesystem records each file's modification time and size; a file changed in place after the probe is detected when read and reported, and a declaration may ask for it to fail the read instead.
- **Amends.** [D18](0018-format-types-plugin-implementations-and-bindings.md): connectors are plugins for storage kinds, serving managed storage targets and external sources, in the layers above. [D62](0062-source-reads-and-publication.md): the runtime opens each input through the connector of its storage kind and the implementation it is bound to, and connectors discover, probe and commit to targets as above. [D63](0063-python-node-sdk.md): the SDK defines the capabilities of connectors. [D65](0065-unit-specification-and-agent-unit-contract.md): access is narrowed by tokens or mounts, credentials reach connectors as providers, and engines that cannot refresh during a scan receive credentials for the unit's remaining deadline.

## Consequences

- A storage kind added through a connector serves managed and external datasets at once, without a release of the runtime.
- Reading a format is written once, in its implementation, whether its files belong to a managed dataset or to a customer.
- A connector never handles a storage credential's value, and an engine's long scan does not fail because a credential expired, within the issuer's limits.
- Data on HPC filesystems can be a managed dataset's storage target where the backend mounts it.
- Third-party connectors reach managed storage only where administrators allow them, and write only where the runtime directs.

## Rejected alternatives

- Connectors that each read their formats. Every storage system would need a connector for every format, and a format would be read differently for managed and external data.
- The runtime reaching managed storage itself while connectors reach external sources. Two paths would reach the same storage kinds with two copies of their access code.
- A connector for files built into the runtime. It would be a path of its own beside connectors ([D57](0057-node-type-contract.md), [D58](0058-behavior-follows-properties.md)).
- Storage credentials handed to connectors as values. A long read would outlive a credential the connector cannot refresh, since the agent's client lives in the runtime ([D65](0065-unit-specification-and-agent-unit-contract.md)).
- Every read through DuckDB, Polars segments included. Predicates without an identical translation would lose the pruning Polars applies when it reads files itself.
- Refusing the read of a source that holds a file matching nothing. A stray file breaks nothing, and whether it matters is its owner's judgment.

## Follow-ups

- Whether an engine picks up a replaced credential during a running scan, for each storage kind; whether DuckDB refreshes credentials on the status S3 returns for an expired token; the limits of shared access signatures; narrowing GCS reads made through DuckDB; and the behavior of a single long request when its credential expires.
- Credentials for services minted by the platform, as for storage.
- Reading systems that one engine reads in place but the other does not, such as databases, and the images that carry the extensions they need.
- Whether the layout check of adoption should report unmatched files rather than refuse the mapping ([D51](0051-adoption-of-existing-data.md)).
- Nodes that deliver to external systems writing through an implementation's `encode`.
