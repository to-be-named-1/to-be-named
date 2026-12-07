# 71. Storage layout and file checksums

Date: 2026-11-28
Applies to: platform.controlPlane, platform.database, platform.agent, platform.unitRuntime, platform.maintenanceUnit.integrityCheck, platform.bundledObjectStorage, objectStorage

## Status

Accepted

Amends [8. Cache keying](0008-cache-keying.md)
Amends [15. Atomic publication](0015-atomic-publication.md)
Amends [23. Artifact storage layout](0023-artifact-storage-layout.md)
Amends [40. Protocol between the control and data planes](0040-protocol-between-the-control-and-data-planes.md)
Amends [51. Adoption of existing data](0051-adoption-of-existing-data.md)
Amends [64. Agent protocol](0064-agent-protocol.md)
Amends [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)
Amended by [81. File revisions and read checks](0081-file-revisions-and-read-checks.md)

## Context

[D23](0023-artifact-storage-layout.md) placed artifacts at identity-addressed paths with the partition before the artifact, and [D51](0051-adoption-of-existing-data.md) made those paths readable. An attempt writes a whole output in one pass, often across many partitions, and DuckDB writes a partitioned output into one prefix in a single statement but can place an artifact's directory under each partition only with one statement per partition, measured six to ten times slower at a thousand partitions. Credentials and mounts narrow access by prefix ([D65](0065-unit-specification-and-agent-unit-contract.md), [D70](0070-connectors-and-storage-kinds.md)), and some issuers allow only a few prefixes per credential, so an artifact spread over many partition prefixes cannot be narrowed to itself. A dataset owns its artifacts: its retention, erasure, deletion and moves act on all of them. [D64](0064-agent-protocol.md) and [D65](0065-unit-specification-and-agent-unit-contract.md) write each request that points at staged data beside that data, on the same storage target. DuckDB's option to overwrite a partitioned output deletes every file already under the target, and DuckDB lists the target before any partitioned write. [D8](0008-cache-keying.md) computes a digest of every file as it is written, but DuckDB writing to object storage itself sends no checksum and passes no bytes through the runtime, while stores keep full-object CRC checksums of what they receive, S3 for every new object, and SHA-256 only of objects uploaded whole with one. Digests serve integrity checks, deduplication, recognized re-uploads and verified copies; none of the platform's commits, reads, versions or cache keys depends on them.

## Decision

Where artifacts and staging live on storage, how an attempt writes an artifact, and which checksums the platform records for each file.

- **Layout.** Under the storage target's base location, paths follow containment: `<tenant-id>/projects/<project-id>/` holds `datasets/<path.name>--<short-id>/<artifact-id>/<partition>/…` for each dataset's artifacts, `artifacts/<artifact-id>/…` for artifacts that belong to no dataset, and `attempts/<attempt-id>/…` for each attempt's commit requests, completion record and log chunks ([D64](0064-agent-protocol.md), [D65](0065-unit-specification-and-agent-unit-contract.md)). A dataset's segment also holds, under a fixed segment of its own, the files of its manifest projection, one for each version ([D76](0076-manifest-projection.md)). The partition segment holds one `key=value` level per partition key, as [D51](0051-adoption-of-existing-data.md) states, and the fixed segments are names the platform defines. Tables staged in a lakehouse table's location ([D55](0055-commits-to-table-format-storage-targets.md)) and adopted files referenced in place ([D51](0051-adoption-of-existing-data.md)) lie outside the tree.
- **One write per artifact.** An attempt writes each output artifact into its own prefix, with its partitions inside it, in one write by an engine or an implementation. The credentials and mounts for that write allow creating objects under the artifact's prefix and listing that prefix, and nothing else, deleting included, and the runtime never uses an engine's option to replace or delete files already present. The one exception is the restore of a flagged version, whose credential may overwrite its altered files with the copies its manifest records ([D81](0081-file-revisions-and-read-checks.md)).
- **Storage layer.** The storage layer is the runtime's wrapper around a connector's reads and writes: it writes only at locations the runtime assigned, asks the store to refuse to overwrite, and computes checksums. Engines that write natively go around it, through the configuration the connector gives them, and are held to the artifact's prefix by credentials and mounts that allow only creating and listing objects there.
- **Checksums.** The platform's storage layer computes a SHA-256 checksum of every file written through it, whoever wrote the file: an implementation, node code or a command-line tool whose files the runtime uploads, an engine writing through the runtime, or the platform itself. A file written around the storage layer, by its own client, carries no SHA-256 checksum, and its manifest entry says so; uploads, which clients write straight to storage ([D4](0004-datasets-as-first-class-objects.md)), are left open below. Where the store holds a full-object checksum of a file, such as CRC64NVME, the manifest records it too; checksums composed from an upload's parts are never recorded, since they change with the part size. Each recorded checksum names its algorithm.
- **Uses and fallbacks.** Deduplication uses only SHA-256 checksums. An integrity check compares either kind, or falls back to size and revision ([D81](0081-file-revisions-and-read-checks.md)). A copy, such as a move to another storage target, is verified by checksums computed from the copy's own stream. No file is read back to compute a checksum unless its dataset's owner asks for verification by rereading, uploads aside.
- **Engines write natively.** An engine writes in its own way by default; for a dataset whose owner asks for SHA-256 checksums of every file, the runtime routes the engine's writes through the storage layer.
- **Amends.** [D8](0008-cache-keying.md): byte digests are SHA-256 checksums, streamed during writes that pass through the storage layer, beside full-object checksums the store holds; no file is reread for them unless its owner asks. [D15](0015-atomic-publication.md): an attempt's location for an output is the artifact's own prefix, its write access allows creating and listing and nothing else, and engine options that replace files are not used. [D23](0023-artifact-storage-layout.md): the paths above, and manifests list each file's checksums with their algorithms where available. [D51](0051-adoption-of-existing-data.md): a dataset's readable prefix places the artifact before the partition. [D40](0040-protocol-between-the-control-and-data-planes.md), [D64](0064-agent-protocol.md) and [D65](0065-unit-specification-and-agent-unit-contract.md): a request that points at staged data is written in its attempt's prefix on the storage target of that data.

## Consequences

- A partitioned output is written in one pass by either engine, however many partitions it spans.
- One prefix narrows an attempt's writes to its artifact, and one prefix narrows a unit's reads to the datasets it reads, on every storage kind.
- An attempt cannot damage another artifact, whatever the engine is asked to do.
- A dataset's raw folder lists artifacts before partitions; which files are current is still known only from the manifest and the projection ([D42](0042-catalog-persistence.md)).
- Files written natively by DuckDB carry no checksum on stores that compute none, and are compared there by size and revision.

## Rejected alternatives

- The partition before the artifact. Each partition would need a write of its own, and an artifact could not be narrowed to one prefix.
- All artifacts directly under the project. Narrowing a unit's reads to a dataset would need a prefix per artifact or access to the whole project.
- Reading every file back to compute its checksum. It doubles the input and output of every write for features the platform's correctness does not need.
- Checksums composed from an upload's parts. They differ whenever a copy uses another part size, so they cannot verify copies.

## Follow-ups

- Whether routing writes through the storage layer costs little enough on real object storage to become an engine's default.
- Which checksum recognizes a re-upload ([D4](0004-datasets-as-first-class-objects.md)), since uploads reach storage without passing through the storage layer: a SHA-256 checksum computed while publication reads the upload, reading whatever validation does not, for every upload or only below a configurable size, above which the store's full-object checksum and size serve.
