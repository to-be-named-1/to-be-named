# 76. Manifest projection

Date: 2026-11-29
Applies to: platform.controlPlane, platform.database, platform.maintenanceUnit.projection, objectStorage

## Status

Accepted

Amends [42. Catalog persistence](0042-catalog-persistence.md)

## Context

Only the catalog knows which files form a managed dataset's current version; the raw files under its prefix include superseded and quarantined artifacts ([D42](0042-catalog-persistence.md), [D71](0071-storage-layout-and-file-checksums.md)). The Iceberg projection gives external engines a consistent view of tables ([D44](0044-minimum-technology-stack.md)), but datasets of other format types, such as alignments, images, documents or models, have none: a pipeline outside the platform, a script, or a customer leaving a hosted control plane sees only folders of artifacts. Keeping data in customer storage is meant to answer lock-in ([D22](0022-deployment-topologies.md)), and it does so only where the files can be understood without the platform. Large manifests are already written to customer storage, in an internal format that only units read ([D42](0042-catalog-persistence.md)). Writes create objects and never overwrite them ([D71](0071-storage-layout-and-file-checksums.md)), and restricted datasets are held back from the Iceberg projection unless their owner allows them ([D44](0044-minimum-technology-stack.md)).

## Decision

How the platform describes every managed dataset's versions in the dataset's own storage, so that its files can be read without the platform.

- **The projection.** After each commit, a job of the maintenance unit, driven by the outbox like the Iceberg projection ([D42](0042-catalog-persistence.md), [D44](0044-minimum-technology-stack.md)), writes a description of the dataset's current version into the dataset's own prefix ([D71](0071-storage-layout-and-file-checksums.md)): its format type, its contract, and each item's key, roles and files, with their paths and checksums, and its partition values ([D69](0069-format-types-and-their-implementations.md)). Paths are written in the storage's own addressing, and external readers bring their own credentials to the storage. Files never move. Tables have both projections.
- **Format.** The description is JSON in a documented, versioned format, specified by a JSON Schema beside the IR's. It is not a kind of IR document, since projects do not commit it.
- **One file for each version.** Each dataset version has its own file, created once and never overwritten, named by the version's number; readers take the highest number, by listing or by trying the next one. Quarantined versions are never projected, and the file of an expired version is deleted with the version.
- **Default.** The projection is on for every managed dataset, and its owner may turn it off. Restricted datasets are held back unless their owner allows them, as for the Iceberg projection ([D44](0044-minimum-technology-stack.md)). External datasets and datasets stored in lakehouse tables need none, since their own systems say what is current.
- **Amends.** [D42](0042-catalog-persistence.md): managed datasets of every format type are readable from outside the platform, through their manifest projection.

## Consequences

- A managed dataset's files can be read without the platform, whatever their format type, so keeping data in customer storage answers lock-in for every family.
- Each version costs one small file, and datasets appended to often write one for each version, kept as long as the version.

## Rejected alternatives

- Current files only through the platform's interfaces. Datasets other than tables could not be read without the platform, and a customer leaving a hosted control plane would keep files no one can interpret.
- Exports on demand. A copy or a description written when asked gives no current view.
- One description of the current version, replaced at each commit. Writes create objects and never overwrite them ([D71](0071-storage-layout-and-file-checksums.md)).
- Copies of the current files in a folder of their own. Every version would double its storage.

## Follow-ups

- The fields of the format and its JSON Schema.
