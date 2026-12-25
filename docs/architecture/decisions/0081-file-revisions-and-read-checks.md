# 81. File revisions and read checks

Date: 2026-12-07
Applies to: platform.controlPlane, platform.database, platform.agent, platform.unitRuntime, platform.maintenanceUnit.probe, platform.maintenanceUnit.integrityCheck, platform.maintenanceUnit.restore, platform.maintenanceUnit.acceptance, datasetOwner, projectMaintainer

## Status

Partial

Amends [4. Datasets as first-class objects](0004-datasets-as-first-class-objects.md)
Amends [8. Cache keying](0008-cache-keying.md)
Amends [12. Streaming readiness](0012-streaming-readiness.md)
Amends [23. Artifact storage layout](0023-artifact-storage-layout.md)
Amends [35. Ephemeral extraction](0035-ephemeral-extraction.md)
Amends [49. Source probes](0049-source-probes.md)
Amends [51. Adoption of existing data](0051-adoption-of-existing-data.md)
Amends [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)
Amends [70. Connectors and storage kinds](0070-connectors-and-storage-kinds.md)
Amends [71. Storage layout and file checksums](0071-storage-layout-and-file-checksums.md)
Amends [74. Reading and writing tabular data](0074-reading-and-writing-tabular-data.md)
Amends [75. Bundled single-machine object store](0075-bundled-single-machine-object-store.md)
Amended by [85. Reading and writing through implementations](0085-reading-and-writing-through-implementations.md)
Amended by [96. Describing data and observing contracts](0096-describing-data-and-observing-contracts.md)

## Context

[D4](0004-datasets-as-first-class-objects.md), [D49](0049-source-probes.md), [D51](0051-adoption-of-existing-data.md) and [D71](0071-storage-layout-and-file-checksums.md) record adopted files, baseline scans and the fallback of integrity checks by size, entity tag and modification time, [D70](0070-connectors-and-storage-kinds.md) records positions over filesystems by modification time and size, and [D49](0049-source-probes.md) reads versioned objects by version identifier. A managed file can still change out of band, through credentials the platform does not hold, and is found only by the next integrity check ([D4](0004-datasets-as-first-class-objects.md)). By the S3 API's documentation, PutObject returns the entity tag and no size or modification time; ListObjectsV2 lists each object's size, entity tag and modification time and no version identifier; ListObjectVersions lists each version's size, entity tag and identifier, newest first, and needs its own permission; HEAD cannot find an older copy; AWS restores a previous version by copying it onto the same key, and lifecycle rules cannot exclude a version. Engines reading storage in place never call the connector. On a local S3-compatible store, copying files to the unit's disk and reading the copies took 1.1 to 2.4 times as long as reading in place for a few files and 4 to 12 times for 512 small files, writing locally and uploading 1.0 to 1.2 times as long as an engine's own write, and 2 times for 512 files; a narrow read in place moved 11 to 20% of the bytes a copy moves.

## Decision

How the platform identifies a file's content, what each read checks, and what happens when a file has changed.

- **Size and revision.** A file's content is identified by its size and its revision, the storage kind's change token: the entity tag on S3, the modification time on a filesystem. Every operation that yields a file returns both, a write's response and a listing alike. A file is unchanged when its size and revision both equal those recorded. No version identifier is stored.
- **Manifest entries.** Each file of a manifest records its size, revision and checksums, taken from the operation that produced it: through the storage layer, which counts the size and computes the SHA-256 checksum as it writes, the revision and any full-object checksum coming from the write's response; for adopted files, from the baseline scan.
- **Pinning.** A position over files records each file's size and revision, whatever the storage kind, and so does a read of a source, a cache key that includes a source's version, and the observation of an external producer. On a store that keeps versions, a read whose file no longer matches lists the versions of that one key, newest first, and reads by its identifier the first whose size and revision match. Probes list no versions ([D96](0096-describing-data-and-observing-contracts.md)).
- **What a read checks.** Every read goes through the connector and compares the size and revision in the response with those recorded, at no extra request; a missing file fails the check. Each dataset's owner, managed or external, declares what a failed check does: **fail** the read and stop the run; **hold**, for a managed dataset, until the version is restored or accepted or a timeout passes; or **report and proceed**, the default. A read in ranges that finds a file changed on a store that keeps no versions fails whatever the owner chose ([D85](0085-reading-and-writing-through-implementations.md)).
- **Proceeding.** The run that proceeds keeps its outputs, and every output whose key chains through them, out of the cache, both for lookup and for storing ([D8](0008-cache-keying.md)), and its provenance marks the read as of altered content. For a managed dataset, proceeding accepts the altered files, as below, once for a flagged version and its altered files. For an external source, which the platform never writes ([D70](0070-connectors-and-storage-kinds.md)), the next probe records the new content as the position.
- **Flagged versions.** A managed version whose files a read or the integrity check finds altered is flagged ([D4](0004-datasets-as-first-class-objects.md)). Runs that hold on it wait, using no compute, and after a restore resume on the same version, intact again; after an accept, on the altered content under the rules of proceeding; after the timeout they fail.
- **Restore.** The dataset's owner or a Maintainer of its project ([D45](0045-isolation-enforcement-and-role-model.md)) restores a flagged version through a job of the maintenance unit: for each altered file, a listing of that key's versions finds the copy whose size and revision match the manifest, and the job copies it onto its own key. The manifest entry takes the copy's revision, and no artifact or version is created, so runs and cached outputs that resolved the version stay valid. The job uses a credential minted for the act and limited to the flagged keys, allowing to list their versions, read a version and overwrite them: a stated exception to writes that only create ([D71](0071-storage-layout-and-file-checksums.md)), since it returns each key to the content its manifest records. A restore is impossible on a store that keeps no versions or for a version the store has expired, and reports the files it could not restore.
- **Accept.** Accepting a flagged version copies its altered files into a new artifact through a job of the maintenance unit, and commits a new version that becomes current like any other; its contract is observed again, and validated where one is declared ([D72](0072-contracts-probes-and-drift.md)).
- **Reading in ranges.** Where no engine reads a storage kind in place, the implementation reads each file through the connector in ranges, each conditioned on the size and revision recorded for it; where a range finds the file changed, the read continues by the version whose size and revision match, as when pinned, where the store keeps versions, and otherwise fails ([D85](0085-reading-and-writing-through-implementations.md)). Item forms are copied to the unit's disk through the connector, each file checked as it is read ([D70](0070-connectors-and-storage-kinds.md)).
- **Credentials.** The credentials of read scopes also allow listing an object's versions and reading a version by its identifier ([D65](0065-unit-specification-and-agent-unit-contract.md), [D70](0070-connectors-and-storage-kinds.md)).
- **Amends.** [D4](0004-datasets-as-first-class-objects.md), [D12](0012-streaming-readiness.md), [D35](0035-ephemeral-extraction.md), [D49](0049-source-probes.md) and [D51](0051-adoption-of-existing-data.md): files are recorded and pinned by size and revision, never by version identifier. [D8](0008-cache-keying.md): a run that proceeded on altered content is kept out of the cache. [D23](0023-artifact-storage-layout.md): manifest entries record size, revision and checksums. [D65](0065-unit-specification-and-agent-unit-contract.md): each input of the execution part carries what a failed check of its files does, and read scopes list and read versions. [D70](0070-connectors-and-storage-kinds.md): positions and read checks cover every storage kind, engines read copies where none reads a storage kind in place, and read scopes list and read versions. [D71](0071-storage-layout-and-file-checksums.md): integrity checks fall back to size and revision, and restore's credential overwrites. [D74](0074-reading-and-writing-tabular-data.md): its follow-up on DuckDB reading pinned versions joins the follow-up below. [D75](0075-bundled-single-machine-object-store.md): records identify files by revision, and a dataset with a flagged version moves only once it is restored or accepted.

## Consequences

- One rule tells whether a file changed on every storage kind, filesystems included, whoever wrote the file.
- An overwritten managed file is caught when it is read, not only at the next integrity check, and outputs computed from it never enter the cache.
- A record taken from a write and one taken from a later listing compare equal.
- Pinned reads and restores need versioned stores; elsewhere a change is detected but its original content cannot be read.
- Copying an item form moves every byte of its files and costs most for many small files.

## Rejected alternatives

- Separate optional fields for the entity tag, the modification time and the version identifier. Whether a field is present would follow what each producer has rather than what consumers use, and facts of one storage kind would enter what every kind shares.
- S3's modification time as the revision. A write's response holds none, so every write would need a request for each file.
- The entity tag together with the version identifier. Listings hold no version identifier, so the record of a write and that of a later listing would differ.
- A version identifier in the S3 address or in the position. Producing it needs a listing of versions on every probe, for the one read that finds a file changed.
- Revision alone as the rule. On filesystems it misses a write within the timestamp's resolution that changed the size.
- Checks only for files the platform did not write. Two rules, and an overwritten managed file would be read silently until the integrity check.
- What a failed check does chosen by each consumer. One dataset would be read differently by its consumers, and its owner could not require strictness.
- Proceeding with the cache unchanged. Outputs computed from altered content would be reused as if computed from the recorded content.
- Keys computed again from the revisions read. Keys are completed before dispatch ([D47](0047-control-plane-structure.md)), so such an output would carry a key no lookup computes.
- Restoring by pointing at the older version. Lifecycle rules cannot exclude a version, so its survival would rest on rules the platform does not own.
- Restoring by deleting the newer versions. It destroys the altered content and races the expiry of versions.

## Follow-ups

- When a connector first lists engines that read or write a storage kind in place: the checks around engines that never call the connector, such as listing a slice's prefixes or reading pinned versions through signed URLs, and where the size, revision and checksums of files that engines write come from.
- The failure class of a failed read check, with the error vocabulary.
- How a unit reports the files whose check failed and the revisions it read.
- The shape of each storage kind's revision, with its address schema.
- Where a dataset's owner states what a failed check does, with the dataset declarations.
