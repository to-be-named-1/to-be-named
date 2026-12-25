# 85. Reading and writing through implementations

Date: 2026-12-11
Applies to: platform.controlPlane, platform.unitRuntime

## Status

Accepted

Amends [18. Format types, plugin implementations and bindings](0018-format-types-plugin-implementations-and-bindings.md)
Amends [69. Format types and their implementations](0069-format-types-and-their-implementations.md)
Amends [70. Connectors and storage kinds](0070-connectors-and-storage-kinds.md)
Amends [74. Reading and writing tabular data](0074-reading-and-writing-tabular-data.md)
Amends [81. File revisions and read checks](0081-file-revisions-and-read-checks.md)
Amended by [86. Memory and CPU of a unit](0086-memory-and-cpu-of-a-unit.md)
Amended by [97. Reading through open](0097-reading-through-open.md)

## Context

[D70](0070-connectors-and-storage-kinds.md) lets engines read and write data themselves where a storage kind lists them. Elsewhere the runtime copied an input's files to the unit's disk, where engines read them, and engines wrote outputs to the unit's disk for the runtime to upload ([D81](0081-file-revisions-and-read-checks.md)). [D18](0018-format-types-plugin-implementations-and-bindings.md) and [D69](0069-format-types-and-their-implementations.md) left `open` and `encode` optional, so an implementation of a type with a hub could leave engines only those copies. Measured on an S3-compatible store with DuckDB 2.0.1, Polars 2.2.0 and pyarrow 26.0.1: DuckDB's output written through an implementation's `encode` took 64.2 seconds against 34.1 for writing to the unit's disk and uploading, on two large files, and 71.1 against 46.1 on 512 files; reading every column of the large files took 10.4 seconds delivered against 3.8 from copies; and a delivered reader at pyarrow's default readahead peaked at about 1.1 to 1.2 GiB, against 0.2 to 0.4 GiB for copies. pyarrow reads a Parquet file in many ranged requests, footer first, where a copy reads each file once.

## Decision

How engines and eager code read and write the data of storage kinds that no engine reads or writes itself, and what an implementation provides for it.

- **Delivered reads.** Where no engine reads a storage kind in place ([D70](0070-connectors-and-storage-kinds.md)), the implementation's `open` reads the items through the connector and gives their data in batches, which the runtime delivers in its type's hub, as Arrow for tables ([D74](0074-reading-and-writing-tabular-data.md), [D97](0097-reading-through-open.md)), to engines and eager code alike. Engines never read copies of input files.
- **Writes through `encode`.** Where no engine writes to a storage kind, the implementation's `encode` writes an output from its hub's form through the storage layer, at the locations the runtime assigns ([D71](0071-storage-layout-and-file-checksums.md)). Engines never write to the unit's disk for upload.
- **Copies serve item forms.** Copies on the unit's disk serve only item forms, for node code and tools that take files, and the files such code returns are uploaded through the storage layer ([D70](0070-connectors-and-storage-kinds.md)).
- **`open` required.** Every implementation of a format type that names a hub provides `open`. `encode` stays optional: an output in a decoded form binds only to a dataset whose implementation can write it ([D69](0069-format-types-and-their-implementations.md)). Readers and the compiler check the requirement across documents, and the loader checks the class.
- **Consistent ranges.** An implementation reads a file in ranges, each conditioned on the size and revision recorded for it ([D81](0081-file-revisions-and-read-checks.md)). Where a range finds the file changed, the read continues by the version whose size and revision match where the store keeps versions, and otherwise fails, whatever the dataset's owner chose.
- **Amends.** [D18](0018-format-types-plugin-implementations-and-bindings.md) and [D69](0069-format-types-and-their-implementations.md): an implementation of a type with a hub provides `open`, and an absent `open` or `encode` no longer falls back to copies. [D70](0070-connectors-and-storage-kinds.md): where no engine reads or writes a storage kind, implementations deliver and encode. [D74](0074-reading-and-writing-tabular-data.md): Parquet is written by engines only where the storage kind lists them, and otherwise by its implementation's `encode`. [D81](0081-file-revisions-and-read-checks.md): engines no longer read through copies, and a read in ranges that finds a file changed on a store without versions fails.

## Consequences

- One path reads and writes the data of every format type, in its implementation, whichever engine runs the segment: stored types are written and cast back in one place.
- The unit's disk holds spills and item forms; no input is copied for an engine and no output is staged for upload.
- Credentials and read checks stay in the connector and the storage layer wherever no engine reads or writes in place.
- Writing through `encode` and reading delivered data are slower than engines writing and reading files on the unit's disk, at the figures above.
- Delivered data and `encode`'s buffers are held in memory where copies were held on disk, each within the budget it receives ([D86](0086-memory-and-cpu-of-a-unit.md)).
- On a store without versions, a managed file changed out of band fails every read of it in ranges, even where its owner chose to report and proceed.
- An implementation of a type with a hub cannot be registered without `open`.

## Rejected alternatives

- Copies on the unit's disk for engines where no engine reads in place, as before. Every byte of the items read is copied and outputs are staged, the unit's disk is sized for both, and each engine casts back the stored types it reads.
- Copies as the fallback for an implementation of a type with a hub that has no `open`. Engines would keep two paths into the data of one type, each with its own checks.
- Proceeding on the content a range finds when the store keeps no versions. The ranges of one read could hold two contents.

## Follow-ups

- Engines reading and writing engine formats through the storage layer, as an alternative to reading in place: the choice between the two, with the first storage kind that lists engines.
