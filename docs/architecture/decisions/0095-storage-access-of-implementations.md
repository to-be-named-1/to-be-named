# 95. Storage access of implementations

Date: 2026-12-25
Applies to: platform.unitRuntime, platform.maintenanceUnit.probe

## Status

Accepted

Amends [69. Format types and their implementations](0069-format-types-and-their-implementations.md)
Amends [70. Connectors and storage kinds](0070-connectors-and-storage-kinds.md)

## Context

[D69](0069-format-types-and-their-implementations.md) lets an implementation read and write only through the access the runtime gives it. [D70](0070-connectors-and-storage-kinds.md) has `open` receive the items with the settings and contract of the artifacts they belong to, and `encode` write access to assigned locations; [D85](0085-reading-and-writing-through-implementations.md) has `open` read each file in ranges conditioned on its recorded size and revision. None says how many artifacts one call covers, what the access offers, or how a written file's path is formed. A managed slice may span artifacts written under different settings and contracts, and a CSV file written under an older contract is parsed only with that contract's columns and order. Measured with pyarrow 26.0.1, Polars 2.2.0 and DuckDB 2.0.1: pyarrow and Polars read Parquet and CSV through a seekable Python file object, and DuckDB through one where fsspec is installed; pyarrow read a footer in 64 KiB of a 1.27 MB file, while Polars' `read_parquet` read the whole file for one column; pyarrow and Polars write to a file object that cannot seek and close none. DuckDB, Polars and pyarrow each give the files they write in partition folders one name in every folder, such as `data_0.parquet`.

## Decision

What one call of an implementation covers, how it reads and writes files, and how items are identified.

- **One artifact per call.** A call receives the items of one artifact with the settings it was written with and its recorded contract, or the items of one external source with its declaration's settings and its contract. The runtime calls once for each artifact of a slice and bridges each result to the slice's contract ([D74](0074-reading-and-writing-tabular-data.md)). `compare` is the exception: each of its two sides carries its own artifact's settings and contract.
- **Reads.** The read access takes a file of the call's items and returns a seekable, read-only file object; each read is a ranged request checked against the recorded size and revision ([D81](0081-file-revisions-and-read-checks.md), [D85](0085-reading-and-writing-through-implementations.md)). Files outside the call's items cannot be read. A method that copies a file to the unit's disk is added with the first format type whose tools take only paths.
- **Writes.** The write access takes an item key, a role, the partition values and, for a role filled by several files, a name part, and returns a writer used as a context manager. The runtime forms the path from the artifact's prefix ([D71](0071-storage-layout-and-file-checksums.md)), one `key=value` level per partition key and the implementation's pattern for the role, the first of a list, with the key in place of `{item}` and the part in place of `*`. Closing the writer completes a write that refuses to overwrite, with its SHA-256 checksum, and gives the file; the runtime checks that an implementation's result names exactly the files it created.
- **By storage category.** The access follows the storage kind's category: files are read and written as above. A service's access takes a location and parameters, such as a cursor, and returns the response's body; parameters stay out of the address, which is the item's identity. The access to tables is designed with what an item is for tables.
- **What implementations never do.** An implementation never lists storage, never receives a credential and never sees prefixes or partition paths.
- **Item keys.** An item's key is unique within its partition of an artifact, and an item is identified by its partition and its key. Two items of one write with the same key in one partition are an error naming both.
- **Amends.** [D69](0069-format-types-and-their-implementations.md): an implementation reads and writes through the accesses above. [D70](0070-connectors-and-storage-kinds.md): a call covers one artifact or source; keys are unique within a partition of an artifact.

## Consequences

- An implementation never mixes settings or bridges contracts; bridging stays in the runtime's casts ([D74](0074-reading-and-writing-tabular-data.md)).
- The names of files an implementation writes always match its own patterns, and no implementation builds the layout of partitions.
- Folders written by common engines and libraries, whose files repeat one name in every partition, can be read and adopted.

## Rejected alternatives

- One call per slice, its items grouped by artifact. Every implementation would bridge contracts, which belongs to the runtime.
- Settings and contract on each item. They would repeat on every item and mean nothing on the items `encode` returns.
- Reads by byte range only. Every implementation would wrap them for its libraries.
- Local copies only. A footer would cost a copy of the whole file.
- Writes by a path relative to the partition or the artifact. Implementations would form names that can differ from their patterns, or build the partition levels themselves.
- Parameters of a service in the address. An item's identity would change with every page.
- Keys unique within an artifact, formed from the path under the root. Keys would carry the folder layout, and a node that keeps keys while writing into other partitions would carry folders that no longer apply.
- Refusing sources and adoptions whose keys repeat. It refuses the default output of common writers, though nothing of the platform breaks.

## Follow-ups

- The access to tables, and a service's request access, with the first connector of each category.
- Where an item's key comes from when node code, a one-to-one node's input and an implementation could each give one.
