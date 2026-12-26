## Decisions

| Decision | What it settles for this container |
|---|---|
| [D5]({workspace}/decisions/Platform#5) | A tenant identifier on every entity |
| [D12]({workspace}/decisions/Platform#12) | Status vocabularies and schemas not limited to terminal states; dataset versions as append-only sequences with positions |
| [D30]({workspace}/decisions/Platform#30) | Isolation enforced on every path, including persistence |
| [D42]({workspace}/decisions/Platform#42) | How the catalog is stored: partition versions by validity interval, the commit transaction, read records and identifiers |
| [D44]({workspace}/decisions/Platform#44) | PostgreSQL 17 or later |
| [D45]({workspace}/decisions/Platform#45) | Row-level security on the tenant, database roles, failing closed, system scope and data access through sqlc and pgx |
| [D47]({workspace}/decisions/Platform#47) | One schema per bounded context, a shared schema, invariants enforced by the database, and the leader's lock and epoch |
| [D48]({workspace}/decisions/Platform#48) | The outbox: one row per subscribed handler, delivery, retries and dead letters |
| [D50]({workspace}/decisions/Platform#50) | Heads, versions and partition versions keyed by line; development run records in separate time partitions |
| [D59]({workspace}/decisions/Platform#59) | Column lineage stored per run and per column with its label, lineage that does not change between runs stored once |
| [D62]({workspace}/decisions/Platform#62) | Observed contracts of external datasets stored per environment binding |
| [D64]({workspace}/decisions/Platform#64) | Enrollments, replica keys and their rotation lineage; the last message of each attempt with its digest and answer, and the enrollment and replica behind each claim, renewal and commit |
| [D65]({workspace}/decisions/Platform#65) | The hash of each attempt's token, and the intents recorded before side-effecting steps |
| [D69]({workspace}/decisions/Platform#69) | Plugin documents of format types and implementations in the registry, and manifests that record each artifact's settings and its format type's size measures |
| [D70]({workspace}/decisions/Platform#70) | Every dataset's storage kind and implementation, and the connectors allowed per storage kind in the plugin registry, and each storage target's provider, narrowing and admission |
| [D71]({workspace}/decisions/Platform#71) | Manifests that record each file's checksums with their algorithms |
| [D72]({workspace}/decisions/Platform#72) | Contracts stored once, keyed by the hash of their canonical form, with each source's confirmation and each declared contract's held runs |
| [D73]({workspace}/decisions/Platform#73) | Artifacts bound to no dataset, with their commits and what keeps them retained |
| [D74]({workspace}/decisions/Platform#74) | The field ID of every column and nested field of a tabular dataset, kept in the catalog |
| [D76]({workspace}/decisions/Platform#76) | Each managed dataset's setting for its manifest projection, which the outbox drives after each commit |
| [D81]({workspace}/decisions/Platform#81) | Each manifest file's size and revision, each dataset's choice of what a failed read check does, and versions flagged as altered |
| [D84]({workspace}/decisions/Platform#84) | Each attempt's allocation, the reason it was escalated and the resource it exhausted |
| [D96]({workspace}/decisions/Platform#96) | Decoded sizes recorded in manifests beside the size measures |
