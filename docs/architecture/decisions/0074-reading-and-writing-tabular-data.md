# 74. Reading and writing tabular data

Date: 2026-11-28
Applies to: platform.controlPlane, platform.unitRuntime, platform.maintenanceUnit.probe, platform.maintenanceUnit.projection

## Status

Accepted

Amends [57. Node-type contract](0057-node-type-contract.md)
Amends [62. Source reads and publication](0062-source-reads-and-publication.md)

## Context

[D69](0069-format-types-and-their-implementations.md) and [D70](0070-connectors-and-storage-kinds.md) leave to each format type its contracts, its hub, and which encodings engines read and write themselves. DuckDB and Polars, the engines of tabular segments ([D32](0032-execution-unit-structure.md)), both read and write Parquet themselves, and both exchange data through the Arrow C stream protocol. Measured with DuckDB 2.0.1, Polars 2.2.0 and pyarrow 26.0.1, they differ on types: neither stores unions, DuckDB has no 16-bit floats, a decimal wider than 38 digits is absent from DuckDB and crashes Polars, intervals and run-end encoded arrays cannot be written to Parquet or read by Polars, and DuckDB relabels zoned timestamps with its session's time zone, turns durations into intervals and fixed-size binary into binary. DuckDB marks a column required whenever the data it wrote held no null. Reading files written under different schemas, DuckDB by default takes the first file's schema and drops columns added later, while Polars refuses without a target schema. Iceberg represents a fixed set of types ([D44](0044-minimum-technology-stack.md)).

## Decision

The tabular format type's contracts and types, how tabular data is read in place, delivered and selected, how it is written, and how inputs are checked against their contracts.

- **The tabular contract.** A contract of `tabular@1` is a schema: its columns, each with a name, a type and whether it may hold nulls. Its types are logical: a contract never states a physical encoding, such as a large, view or dictionary variant, or a writer's metadata. Column order is kept for display and for positional outputs but is not part of a contract's identity: the canonical form orders columns by name ([D72](0072-contracts-probes-and-drift.md)). Rows and bytes are its size measures, and Arrow is its hub.
- **Allowed types.** `tabular@1` allows the types that Parquet stores and both engines read and write faithfully: booleans; signed and unsigned integers of 8 to 64 bits; 32- and 64-bit floats; decimals of up to 38 digits; dates; times in microseconds; timestamps with or without a time zone, in seconds, milliseconds, microseconds or nanoseconds; strings and binary; lists, structs and maps of these; and null. Unions, 16-bit floats, wider decimals, intervals, durations, run-end encoded arrays and list views are outside it. A later version of the type may add types. Each allowed type states its Iceberg type or that it is not projectable; a column that is not projectable is reported by the projection, and its owner may declare a cast or opt the dataset out ([D44](0044-minimum-technology-stack.md)).
- **Zoned timestamps.** A timestamp with a time zone is an instant. The contract records whether a column is zoned and its unit but never its zone, as Iceberg does. DuckDB sessions run in UTC.
- **Types outside the set.** A probe reports the columns of an external source whose types `tabular@1` does not allow, and the review offers to adjust and declare the contract with a cast ([D72](0072-contracts-probes-and-drift.md)). No type is converted silently.
- **Nullability.** An observed contract states every column as nullable. Only a declared contract states that a column holds no nulls, and `validate` enforces it.
- **Casts at boundaries.** The runtime casts data to its contract's types wherever it passes from one segment to the next and wherever it is delivered, so that a difference an engine introduces is cast back.
- **Reading in place.** Parquet is read in place by both engines, and Iceberg and Delta tables and Postgres tables by the engines that read them ([D70](0070-connectors-and-storage-kinds.md)), through their connectors and implementations. CSV and JSON Lines are read delivered, since the engines are not known to parse them alike. The encodings that engines read in place form a vocabulary of the SDK.
- **Delivered data.** A delivered input is an object that exports an Arrow C stream (`__arrow_c_stream__`), which pyarrow, Polars and DuckDB all produce and consume, with batches cast to the contract's types; the runtime passes a hint of batch size. A stream is read once; an input scanned twice is first held in a DuckDB temporary table.
- **Negotiated selection.** The runtime may pass a delivered reader a selection: the columns needed, of which the reader returns at least these, and predicates. Predicates are an AND list of expression trees from the SDK: comparisons of a column with a literal, membership in a list, null checks, and their conjunctions, disjunctions and negations, with literals typed by the contract, SQL's semantics of nulls, comparisons of floats only for data without NaN, and a bounded size. A limit is passed only when every predicate is exact. The reader answers for each predicate whether it applied it exactly, inexactly or not at all, and the runtime applies every predicate not applied exactly again. Polars plans supply selections when they run, and eager blocks supply none. Selections never enter cache keys.
- **Writing.** Parquet is written by the engines, through DuckDB's `COPY` and Polars' sinks, with options the implementation supplies; CSV and JSON Lines are written by their implementations from Arrow. Every Parquet file carries column statistics, the partition key columns and the contract's types, and takes its compression, row-group size and target file size from the implementation's settings. In a dataset that is projected, each column takes the Parquet type the Iceberg specification gives for its Iceberg type, such as timestamps in microseconds and unsigned integers widened ([D44](0044-minimum-technology-stack.md)). Partitions are `key=value` directories inside the artifact ([D71](0071-storage-layout-and-file-checksums.md)), each file is one item, and compacting small files is maintenance. The item form of `tabular@1` is Parquet files in the role `data`.
- **Checksums of engine writes.** Polars sends a full-object CRC64NVME checksum with what it writes to object storage and DuckDB sends none, so files DuckDB writes carry such a checksum only on stores that compute one themselves, as S3 does. For a dataset whose owner asks for SHA-256 checksums, DuckDB writes through a filesystem the runtime registers, and Polars through file objects the runtime provides, both computing them as they write ([D71](0071-storage-layout-and-file-checksums.md)).
- **The check when opening.** A managed input read in place has the manifest's contract confirmed against the schema the engine resolves, and an external input read in place against the schema the engine resolves when binding it. A delivered input is checked against its stream's schema after the cast. A difference is handled as the contract's mode states ([D72](0072-contracts-probes-and-drift.md)).
- **Partitions written under different contracts.** A slice is read under the current contract: added nullable columns are filled with nulls, widened types are cast up and removed columns dropped, and a change no cast bridges stops the read with an error naming the items. The runtime always gives the engine the target contract: DuckDB reads by name with casts, never taking the first file's schema, and Polars reads with the target schema, inserting missing columns, ignoring removed ones and casting integers, decimals and floats up.
- **Types engines handle differently.** Where the engines or implementations of a format type handle different sets of its types, as later versions of `tabular` may: implementations declare the types they store, a contract with a type its implementation cannot store is an error where it is declared or observed, and each engine's support, established by conformance, makes the engine eligible only for nodes whose contracts it handles ([D57](0057-node-type-contract.md)).
- **Conformance.** Conformance writes through both engines and checks that both read every allowed type, and slices written under different contracts, identically.
- **Amends.** [D57](0057-node-type-contract.md): an engine is eligible for a node only where it handles the types of the node's contracts. [D62](0062-source-reads-and-publication.md): the runtime stages an output in the encoding of the implementation its dataset is bound to, with its format type's size measures; a managed tabular dataset on object storage is staged as Parquet ([D44](0044-minimum-technology-stack.md)).

## Consequences

- Every type a tabular contract holds is read and written alike by both engines, so a dataset's types never decide a node's engine.
- An owner whose source holds a type outside the set learns it at registration and chooses a cast.
- A delivered reader need not apply any selection to be correct; selections only reduce what it reads.
- A slice is read alike by both engines, whatever contracts its partitions were written under.

## Rejected alternatives

- Every Arrow logical type allowed, with engines that cannot handle a type made ineligible. Wider decimals crash Polars, and DuckDB changes zoned timestamps and durations without failing, so eligibility would not catch every difference.
- Converting types outside the set to strings or JSON. The data would change silently.
- The zone label of zoned timestamps as part of a contract's identity. The same instants written by engines in different session zones would have different contracts.
- Nullability as observed in files. An observed contract would change with whether the data held nulls.
- The engines' default reads of partitions with different schemas. DuckDB drops columns added later, and Polars refuses.
- Delivered data typed as pyarrow's classes. The stream protocol lets any producer hand over data without pyarrow.
- Selections in cache keys. A selection changes how much is read, never the result.

## Follow-ups

- Selections for DuckDB plans, obtained at derivation, with the format of derivation results.
- Reading CSV and JSON Lines in place, once conformance shows that both engines parse them alike.
- Whether DuckDB reads pinned object versions ([D49](0049-source-probes.md)), and the permission to read object versions in the credentials minted for scopes.
- The file objects through which Polars writes and the cast options of its scans are unstable interfaces of Polars, to be watched on each upgrade.
