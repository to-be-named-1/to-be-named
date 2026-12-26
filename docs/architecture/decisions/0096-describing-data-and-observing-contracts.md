# 96. Describing data and observing contracts

Date: 2026-12-25
Applies to: platform.controlPlane, platform.database, platform.unitRuntime, platform.maintenanceUnit.probe

## Status

Accepted

Amends [17. Dataset families and first-release scope](0017-dataset-families-and-first-release-scope.md)
Amends [18. Format types, plugin implementations and bindings](0018-format-types-plugin-implementations-and-bindings.md)
Amends [23. Artifact storage layout](0023-artifact-storage-layout.md)
Amends [34. Capacity and size](0034-capacity-and-size.md)
Amends [47. Control-plane structure](0047-control-plane-structure.md)
Amends [49. Source probes](0049-source-probes.md)
Amends [51. Adoption of existing data](0051-adoption-of-existing-data.md)
Amends [62. Source reads and publication](0062-source-reads-and-publication.md)
Amends [69. Format types and their implementations](0069-format-types-and-their-implementations.md)
Amends [70. Connectors and storage kinds](0070-connectors-and-storage-kinds.md)
Amends [72. Contracts, probes and drift](0072-contracts-probes-and-drift.md)
Amends [74. Reading and writing tabular data](0074-reading-and-writing-tabular-data.md)
Amends [81. File revisions and read checks](0081-file-revisions-and-read-checks.md)
Amends [86. Memory and CPU of a unit](0086-memory-and-cpu-of-a-unit.md)

## Context

[D69](0069-format-types-and-their-implementations.md) gives every implementation `validate`, which checks that items are well formed and meet a declared contract, and `metadata`, which reports the size measures, the observed contract and statistics; [D49](0049-source-probes.md), [D62](0062-source-reads-and-publication.md) and [D72](0072-contracts-probes-and-drift.md) have probes read a source's contract through `metadata`, once per source at run start. [D72](0072-contracts-probes-and-drift.md) has `validate` enforce a declared contract, and [D74](0074-reading-and-writing-tabular-data.md) a declared absence of nulls. [D34](0034-capacity-and-size.md) and [D47](0047-control-plane-structure.md) size a unit's input from the uncompressed sizes that Parquet footers record, with an expansion factor per type. The same reading of a file served both functions, and a probe that read every file at each run grew with the source.

Measured with pyarrow 26.0.1, DuckDB 2.0.1 and Polars 2.2.0, memory in Linux containers:
- **Sizes.** The peak memory of a held table, a DuckDB sort and a Polars sort, divided by the data's size as Arrow in the contract's plain types, varied 1.16 to 1.72 times over five tables, against 9.36 to 12.69 times for the footers' uncompressed size and 7.83 to 10.91 times for the file size; the footers' figure was 1,114 times too low on a partition key column and 57 times on repeated text. Estimated from a footer column by column, values times width with text counted at the larger of its recorded size and 24 bytes a value, it came within 0.97 to 1.48 times of the exact size on real tables, and 0.58 times on repeated text. Counting it while writing cost 0.35 to 0.54% of the write.
- **Inferred contracts.** Inferred alone, CSV files of one source gave two contracts over 20 daily files of taxi trips and four to six over 31 files of web analytics; inferred under the contract recorded before, one in every source. pyarrow read `007` as 7 where a whole number was expected. Two inferred types combined by rule gave the type that inferring over both files together gave, in 105 of 105 pairs.
- **The platform's files.** Read back from footers alone, 12 of 28 types the storage mapping writes came back as other types; with the contract written into the footer, all 28 did, for 749 bytes.
- **Errors.** pyarrow and DuckDB pass on an error that a file object raises while they read through it, while Polars turns it into an exception that `except Exception` does not catch. pyarrow's messages quote values and whole rows of CSV.
- **Nulls.** Counting nulls where a contract allows none, nested fields included, on each batch as the runtime casts it took 0.31 to 0.55% of writing the same data as Parquet; the footers' null counts are right only for top-level columns.

## Decision

What implementations report about data, when they look, how observed contracts form and change, and who enforces a declared contract.

- **Quick and full.** One required capability, `describe`, replaces `validate` and `metadata`, with two depths. A quick look reports what the files state about themselves, or a sample where they state nothing: when a source is registered, by probes at run start and by sensors, and at adoption. A full look reads every row a reader would read: files that node code returns, uploads, a change or upgrade of a dataset's implementation, accepted files, and on request of an owner, by a job of the maintenance unit. Neither runs for outputs of `encode`, for inputs read through `open` or for integrity checks. A quick look opens every file it is given.
- **What is reported.** Each item's size measures, bytes from the file's size, and its decoded size where known; the observed contracts, each with the items it covers, whether it was inferred and from which sample, and the columns or fields the type cannot hold with the nearest type it can; and findings. `encode` reports the measures of what it wrote, without contracts or findings. The runtime adds the measures per partition and artifact, and keeps only the sums for managed datasets; a complete read through `open` gives exact counts too, made by the runtime on the stream.
- **Decoded size.** The bytes of the data as Arrow in the contract's plain types is the planner's basis for sizing memory, in place of footers' uncompressed sizes. It is exact from `encode`, a full look and a complete read, and a quick look estimates it where that reads nothing more, for Parquet from the footer column by column; otherwise the file's size stands in. The factors that turn it into a memory estimate differ by operation.
- **Sources file by file.** A probe compares the listing with its last report by path, size and revision, looks quickly at new and changed files only, drops removed ones, and adds up and combines what it found in each file, which is kept beside the position and never in it. Everything is looked at again when the implementation's version, its settings or the declared contract changes.
- **The expected contract.** The describe functions receive the contract to expect: the declared one, else the one recorded; for files node code returns, the contract `encode` would have been given; none where nothing is known. It settles, column by column and into nested fields, only what the files leave open. A type the files state is reported as it is; a column without a type takes the expected one where every value read fits it unchanged, and is otherwise inferred over the files of the call together; a type the format type cannot hold takes the expected one where it can be converted to it, and is otherwise reported with its nearest type. The implementation is not told whether the contract is declared or observed, and nullability is never compared as part of a type.
- **Contracts in the platform's files.** Every Parquet file the platform writes carries its contract in its footer, under a key of the platform's, so that it states its types although the storage mapping loses some; a type stated there counts only where the stored type agrees with it.
- **Combining observed contracts.** When a file no longer fits an observed contract, the runtime combines its types with the recorded ones by rule, without looking at other files again. For files that state no types: empty gives way, whole and decimal numbers give a 64-bit float, a date and a timestamp give a timestamp, and anything else gives text; a type never narrows back by itself. For files that state types: the format type's widening, and otherwise a conflict reported to the owner. A declared contract is never combined.
- **Who enforces a declared contract.** The runtime casts every batch it reads or writes to the contract's types ([D74](0074-reading-and-writing-tabular-data.md)), and checks it for nulls where the contract allows none, nested fields included, stopping at the first batch that holds any. A full look reports what breaks a declared contract in files that no implementation wrote. `encode` observes no contract. Outputs in an item form are checked from their copies on the unit's disk and uploads at publication; nothing written is read back.
- **Findings.** Only the describe functions report findings, one for each code, item and place, with an optional message that passes the filter of error messages ([D64](0064-agent-protocol.md)); the platform's implementations put no data values in it. Storage failures are never findings: the runtime's access remembers its own failures and raises them in place of the report.
- **Amends.** [D17](0017-dataset-families-and-first-release-scope.md), [D18](0018-format-types-plugin-implementations-and-bindings.md) and [D69](0069-format-types-and-their-implementations.md): an implementation provides `describe` in place of `validate` and `metadata`, and the runtime adds the totals. [D23](0023-artifact-storage-layout.md): manifests record decoded sizes beside the size measures. [D34](0034-capacity-and-size.md), [D47](0047-control-plane-structure.md) and [D86](0086-memory-and-cpu-of-a-unit.md): decoded sizes, with factors by operation, replace footers' uncompressed sizes and one expansion factor. [D49](0049-source-probes.md), [D51](0051-adoption-of-existing-data.md), [D62](0062-source-reads-and-publication.md) and [D72](0072-contracts-probes-and-drift.md): probes and the baseline scan look quickly at new and changed files, and a source's contract comes from `describe`. [D70](0070-connectors-and-storage-kinds.md): a source's contract, a service's included, is read by `describe`. [D72](0072-contracts-probes-and-drift.md) and [D74](0074-reading-and-writing-tabular-data.md): a declared contract is enforced by the runtime's casts and checks and by full looks; the platform's Parquet files carry their contract. [D81](0081-file-revisions-and-read-checks.md): probes list no versions.

## Consequences

- A probe's cost grows with the files that changed, not with the source.
- Plans are sized from a figure that tracks memory whichever engine produced the data.
- A source whose files state no types settles on one contract and keeps it while new files fit it.
- Every implementation enforces declared contracts alike, since the runtime does it once for all.
- A failure to reach storage is never reported as damaged data.

## Rejected alternatives

- `validate` and `metadata` as separate functions. Both read the same files, and a weaker guarantee for one of them is the quick depth of one function.
- Footers' uncompressed sizes as the planner's basis. They miss the memory of decoded data by the factors above, differently for every column.
- One contract per source, looked at again whole at every change. The cost grows with the source, and a contract recorded per source cannot be combined again when files go.
- Inferring each file's types without an expected contract. A source's contract would change from file to file.
- Taking an expected type wherever pyarrow can cast a value to it. `007` becomes 7.
- Expected types winning wherever the storage mapping allows, without a contract in the footer. A source that really widens a small integer would go unnoticed until a value does not fit.
- Looking at every file again when a new file does not fit. The combined type is the same, at the cost of reading every file.
- `encode` checking the declared contract and counting findings. Every implementation would repeat the runtime's check, and the rest of a write that breaks the contract is wasted.
- Findings without text. Implementations could not explain a finding beyond its code.
- Catching every library error on a file as a finding. A storage failure would read as a damaged file.

## Follow-ups

- Where the per-file values of a probe are stored, and how a probe compares them.
- What a run does when an observed source's files state types that conflict.
- The factors by operation that turn a decoded size into a memory estimate.
- Where exact counts learned later by a complete read are kept, and how adopted files in formats that state no row counts are counted, with the first such format.
- Who enforces a declared absence of nulls where an engine reads or writes data in place.
- The codes of findings, with the error vocabulary.
