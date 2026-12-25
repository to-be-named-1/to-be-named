# 23. Artifact storage layout

Date: 2026-10-11
Applies to: platform.controlPlane, platform.unitRuntime, platform.bundledObjectStorage, objectStorage

## Status

Accepted

Amended by [42. Catalog persistence](0042-catalog-persistence.md)
Amended by [44. Minimum technology stack](0044-minimum-technology-stack.md)
Amended by [51. Adoption of existing data](0051-adoption-of-existing-data.md)
Amended by [55. Commits to table-format storage targets](0055-commits-to-table-format-storage-targets.md)
Amended by [64. Agent protocol](0064-agent-protocol.md)
Amended by [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)
Amended by [69. Format types and their implementations](0069-format-types-and-their-implementations.md)
Amended by [71. Storage layout and file checksums](0071-storage-layout-and-file-checksums.md)
Amended by [81. File revisions and read checks](0081-file-revisions-and-read-checks.md)
Amended by [96. Describing data and observing contracts](0096-describing-data-and-observing-contracts.md)

## Context

**Identity-addressed rather than content-addressed storage** (D23). A content-addressed path needs the hash before the final location is known, forcing a second write of large outputs.

## Decision

Artifacts are stored at identity-addressed paths, and the artifact itself is a manifest in the catalog. Content hashes are attributes of an artifact rather than the basis of its location.

- **Paths.** Under a storage target's base location, files are written directly to `<tenant-id>/projects/<project-id>/datasets/<path.name>--<short-id>/<artifact-id>/<partition>/…` for a dataset's artifacts, and to `<tenant-id>/projects/<project-id>/artifacts/<artifact-id>/…` for artifacts that belong to no dataset, with the identifier assigned before writing ([D51](0051-adoption-of-existing-data.md), [D71](0071-storage-layout-and-file-checksums.md)). Content-addressed paths would require a hash before the final location is known, and therefore a second write for large outputs, since object stores have no inexpensive rename.
- **Manifest.** Each artifact's catalog record lists its items, which for data stored as files are its files with their sizes, revisions and checksums, each checksum naming its algorithm, where available ([D71](0071-storage-layout-and-file-checksums.md), [D81](0081-file-revisions-and-read-checks.md)), and the roles they play ([D69](0069-format-types-and-their-implementations.md)). It records the settings the artifact was written with, its contract, statistics (bytes and its format type's size measures per partition being mandatory, [D34](0034-capacity-and-size.md), with the decoded size where known, [D96](0096-describing-data-and-observing-contracts.md)) and partition values, a canonical hash where under the [D8](0008-cache-keying.md) threshold, its preview reference, the producing task run and its storage target ([D4](0004-datasets-as-first-class-objects.md)). A dataset adopted with a manifest of the platform's own may reference files outside the prefix ([D51](0051-adoption-of-existing-data.md)).
- **Immutability.** Files are never overwritten with new content: the access for each write allows creating and listing files and nothing else ([D71](0071-storage-layout-and-file-checksums.md)). Any change produces a new artifact. The one write to an existing key is a restore, which puts back the content its manifest records ([D81](0081-file-revisions-and-read-checks.md)).
- **Staging.** An attempt's prefix, `<tenant-id>/projects/<project-id>/attempts/<attempt-id>/` on each storage target it writes, holds the requests its unit hands to the agent, the unit's completion record and the chunks of its log, while the files it writes lie under the prefixes of their artifacts ([D64](0064-agent-protocol.md), [D65](0065-unit-specification-and-agent-unit-contract.md), [D71](0071-storage-layout-and-file-checksums.md)).
- **Deduplication.** Optional and asynchronous: where SHA-256 checksums match ([D71](0071-storage-layout-and-file-checksums.md)), a later manifest may reference an earlier artifact's files and the duplicate is removed.
- **Collection.** Garbage collection marks everything referenced by a retained, cached, pinned or provenance-protected manifest, and removes the rest. Provenance protection beyond ordinary retention applies only where the reproducibility setting is on ([D36](0036-data-engineering-practice-first-reproducibility-by-choice.md)). Amended by [D44](0044-minimum-technology-stack.md): files of a projected dataset are deleted only after the Iceberg snapshots that reference them have expired.
- **Layers.** A dataset snapshot references partition versions, which reference artifact manifests, which reference files. Amended by [D42](0042-catalog-persistence.md): a snapshot selects partition versions by validity interval rather than listing them. Where the storage target is an Iceberg or Delta table, the manifest lists the files staged for it, which the table's own commit adds after the platform's ([D55](0055-commits-to-table-format-storage-targets.md)).
