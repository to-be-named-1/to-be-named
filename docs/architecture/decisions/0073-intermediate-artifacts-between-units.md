# 73. Intermediate artifacts between units

Date: 2026-11-28
Applies to: platform.controlPlane, platform.database, platform.agent, platform.unitRuntime

## Status

Accepted

Amends [64. Agent protocol](0064-agent-protocol.md)
Amends [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)

## Context

A unit reads its inputs from storage and writes its outputs to storage, and nodes share memory only inside a unit ([D32](0032-execution-unit-structure.md)). Outputs are stored where fusion places a unit boundary ([D33](0033-automatic-fusion.md)), where an author pins a cache boundary or runs a node as a unit of its own ([D33](0033-automatic-fusion.md)), and where a development run keeps intermediates for inspection ([D50](0050-development-mode.md)). Cache keys belong to nodes, so a stored output's key does not change when fusion regroups nodes ([D8](0008-cache-keying.md)). [D65](0065-unit-specification-and-agent-unit-contract.md)'s execution part lists an output as published, passed to a later segment or a value, but not as stored for a later unit, and [D64](0064-agent-protocol.md) commits only datasets, publication groups and appends. A consumer must never read the output of an attempt that was presumed lost and replaced.

## Decision

What an output stored for a later unit or for inspection is, how it is written, recorded, read and kept.

- **Unpublished artifacts.** An output stored for a later unit, at a boundary that fusion chose or that its author pinned, or kept for inspection, is an artifact bound to no dataset: unpublished. It has a manifest, items with their roles, a contract and, where it is partitioned, partition values, and is written and read through a format implementation like a dataset ([D69](0069-format-types-and-their-implementations.md)). Pinning an output keeps it as a cache boundary within its workflow; binding it to a dataset is what publishes it.
- **Implementation.** Intermediates of each format type use an implementation that administrators set for the type, by default the one the platform publishes for it, such as Parquet for tables, with the settings they give it, which each artifact records ([D69](0069-format-types-and-their-implementations.md)). An item form already in that implementation's encoding is stored as it is.
- **Location.** Intermediates are stored on the storage target of the run's project, under its artifacts without a dataset ([D71](0071-storage-layout-and-file-checksums.md)). A producer and a consumer that cannot reach the same storage are a constraint the planner meets when placing units ([D26](0026-placement-constraints.md)).
- **Recording.** An intermediate is recorded through a commit of its own, fenced as every commit is ([D15](0015-atomic-publication.md), [D64](0064-agent-protocol.md)), without a dataset version. The dispatcher then hands its manifest to the consuming unit and the cache records it under its node's key ([D8](0008-cache-keying.md)).
- **Retention.** An intermediate at a boundary fusion chose is kept while a cache entry, a pinned plan or a run in progress refers to it. One at a pinned boundary is kept for as long as the owner's retention of cache entries says. One kept for inspection is kept as its development run's setting says ([D50](0050-development-mode.md)).
- **The consuming unit.** To the unit that reads it, an intermediate is an ordinary input, named by its artifact rather than by a dataset version, with its manifest, its contract's hash and its implementation.
- **Amends.** [D64](0064-agent-protocol.md): a commit unit may also be one artifact bound to no dataset. [D65](0065-unit-specification-and-agent-unit-contract.md): an output may be stored for a later unit, and an input may be an artifact.

## Consequences

- Intermediates are read like any input, including in place by engines that read their encoding, and need no reader of their own.
- A consumer never reads the output of an attempt that was replaced.
- An author's pinned boundaries survive regrouping by fusion, since they are cached by node.

## Rejected alternatives

- Reporting intermediates only in the producing attempt's end report. Without fencing, the output of a presumed-lost attempt could reach its consumer.
- A storage format fixed by the platform for all intermediates of a type. Which values the record leaves open would be fixed in code, and administrators could not choose the implementation.
- Copying intermediates between storage that different pools reach. Placement keeps producer and consumer where both reach the data, without doubling it.

## Follow-ups

- Streaming an intermediate from producer to consumer before it is committed, with streaming ([D6](0006-streaming.md), [D12](0012-streaming-readiness.md)).
