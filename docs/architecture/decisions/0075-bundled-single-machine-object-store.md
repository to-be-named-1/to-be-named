# 75. Bundled single-machine object store

Date: 2026-11-28
Applies to: platform.agent, platform.bundledObjectStorage

## Status

Partial

Amended by [81. File revisions and read checks](0081-file-revisions-and-read-checks.md)

## Context

Self-hosted installations without object storage of their own use a bundled S3-compatible store as their default storage target, which keeps one storage path in every deployment ([S25]({workspace}/documentation#7.27), [D4](0004-datasets-as-first-class-objects.md)). The same store serves well for developing and testing workflows locally and for the integration tests of connectors and engines, which must exercise listing, ranged reads, entity tags, multipart writes, object versions, session policies and expiry. MinIO's community edition stopped publishing images in October 2025 and was archived upstream in February 2026, without further security fixes. Garage answers every request for a bucket's versioning with versioning disabled. moto enforces access policies only on request and calls its enforcement basic, and LocalStack enforces them only in its paid edition. SeaweedFS added session policies recently. RustFS, under Apache-2.0, reached version 1.0 in September 2026 and publishes an official image. In spikes against RustFS 1.0.7, with MinIO for comparison, a credential obtained through `AssumeRole` with a session policy limited to one prefix could read and write that prefix and nothing else, from boto3, DuckDB, Polars, obstore and PyArrow; credentials lasted from 900 to 43,200 seconds and were refused once expired; and multipart uploads, create-only writes, pre-signed URLs, CORS, lifecycle rules, recovery of deleted objects from earlier versions and restarts all behaved as on S3. Copying a bucket to another store kept every file's SHA-256 checksum but changed the entity tags of multipart objects, and copied only current versions. RustFS releases about weekly and fixes security issues only in its latest release.

## Decision

Which store is bundled, where else it is used, and how its credentials, migration, backup and upgrades work.

- **The store.** RustFS is the bundled object store: the default storage target of self-hosted single-machine installations without object storage of their own, the store of local development and of testing workflows, and the S3 server of integration and conformance tests in CI. One image, pinned by version, serves all three, and tests run it as a compose service under a profile of its own. Any S3-compatible or cloud object storage can be configured instead ([D4](0004-datasets-as-first-class-objects.md)).
- **Credentials.** The agent mints the credentials of each scope through RustFS's `AssumeRole`, narrowed by a session policy ([D65](0065-unit-specification-and-agent-unit-contract.md)); scope policies include permission to list and read object versions, which RustFS requires for versioned reads ([D81](0081-file-revisions-and-read-checks.md)).
- **Moving datasets elsewhere.** Moving datasets from the bundled store to another storage target copies their files, verified by checksums computed from the copy's own stream ([D71](0071-storage-layout-and-file-checksums.md)), and leaves their manifests unchanged. Records that identify files by revision, the file sets of probes ([D49](0049-source-probes.md)) and adopted files ([D51](0051-adoption-of-existing-data.md)), are taken again after the move. Only current versions are copied, since the platform overwrites a file only when a restore puts back the content its manifest records ([D81](0081-file-revisions-and-read-checks.md)); a dataset with a version flagged as altered moves only once that version is restored or accepted, so that no altered content is copied.
- **Backup.** Postgres is backed up first, then the store. The store's bucket is versioned, earlier versions expire only after longer than the backup window, and lifecycle rules abort stale multipart uploads, so a restore never references a file collected after the database was backed up.
- **Durability.** A single-machine installation keeps one copy of its data, on the host's disk, and its documentation says so.
- **Upgrades.** The pinned version follows RustFS's latest patch release, since only that release receives security fixes, and the license of each new version is checked before it is adopted.
- **License.** RustFS is licensed under Apache-2.0, with dependencies under permissive licenses and MPL-2.0, and runs as a separate process in its own container. Its contributor agreement allows its maintainers to license later versions differently. Its official image is built on Alpine, which carries BusyBox under GPL-2.0, so redistributing that image, as in an air-gapped bundle, carries GPL duties that an image built by the platform from RustFS's binary avoids.
- **Status.** The status is Partial: the store, its credentials, migration and backup are decided, while its license compatibility is reviewed with the platform's license ([D5](0005-distribution-and-tenancy.md)).

## Consequences

- Single-machine installations, local development and CI exercise the same storage path as installations on cloud object storage, including narrowed and expiring credentials.
- Datasets move off the bundled store without rewriting manifests.
- The platform tracks RustFS's releases closely, and replaces it through the S3 interface should its license change.

## Rejected alternatives

- MinIO's community edition. It receives no security fixes since it was archived upstream; a community image of it remains the fallback for tests, should RustFS stop passing them.
- Garage. It does not keep object versions, on which pinned reads rely ([D49](0049-source-probes.md)).
- SeaweedFS. Its session policies are recent and were not tested; it is the next fallback for tests.
- moto and LocalStack. Neither enforces session policies in its free edition.
- The local filesystem. Browser uploads through pre-signed URLs, narrowed credentials and external reads of projected tables would need paths of their own.

## Follow-ups

- License compatibility, reviewed with the platform's license ([D5](0005-distribution-and-tenancy.md)).
- Whether the platform builds its own image of RustFS.
