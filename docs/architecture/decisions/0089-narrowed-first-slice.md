# 89. Narrowed first slice

Date: 2026-12-22
Applies to: platform.agent, platform.controlPlane, platform.maintenanceUnit.projection, icebergCatalog, kubernetes

## Status

Accepted

Amends [29. First development slice](0029-first-development-slice.md)
Amends [44. Minimum technology stack](0044-minimum-technology-stack.md)

## Context

The first slice set by [D29](0029-first-development-slice.md) takes longer to design and build than the team wants to spend before it runs end to end, and its design and its code draw on the same people. Parts that can be added later without migrating data and without changing a persisted schema or the wire protocol can follow it at no extra cost to building them later.

## Decision

What the first development slice defers from the scope of [D29](0029-first-development-slice.md), what it keeps, and how a deferred part returns.

- **Deferred.** These follow the first slice:
  - Kubernetes: the agent's Kubernetes backend and the Kubernetes deployment. The slice runs on Docker.
  - The Iceberg projection ([D42](0042-catalog-persistence.md), [D44](0044-minimum-technology-stack.md)), its catalogs, projection by default, and the derived Parquet copy of a tabular upload, which exists where projection is on ([D4](0004-datasets-as-first-class-objects.md)).
  - The manifest projection ([D76](0076-manifest-projection.md)).
  - Control flow beyond run rules with conditions ([D41](0041-ir-text-form-round-trip-and-structure.md)): map, bounded loops in either execution mode, carried state and the loop scope, branch joins and switch ([D2](0002-graph-model.md), [D46](0046-control-flow-constructs.md)).
  - Of what a failed read check does ([D81](0081-file-revisions-and-read-checks.md)), hold and report and proceed, with flagged versions, restore, accept and the integrity check. The slice offers fail, as its default, and refuses the others where a dataset declares them.
  - Built-in node types beyond those the slice's workflows need ([D27](0027-ibis-for-relational-node-definitions.md)).
  - Configuring the settings of pools ([D84](0084-resource-limits-and-exhaustion.md), [D86](0086-memory-and-cpu-of-a-unit.md)): the slice uses one value of each, its default where the record gives one.
- **Kept.** The split between the planes, with the pull-based agent in every deployment and a control plane that never calls a backend's API ([D29](0029-first-development-slice.md)); high availability, with control-plane replicas in roles, leader election and its epoch, and routing to the leader behind a load balancer ([D47](0047-control-plane-structure.md)), and agent replicas adopting attempts ([D40](0040-protocol-between-the-control-and-data-planes.md)); signed agent calls ([D52](0052-agent-identity-by-message-signatures.md)); the resource sampler and escalation ([D84](0084-resource-limits-and-exhaustion.md)); canvas authoring and round-tripping to text ([CORE 1.1]({workspace}/documentation#3), [CORE 1.6]({workspace}/documentation#3)); isolation on every access path ([D30](0030-tenancy-and-isolation-enforcement.md)).
- **Seams.** What lets a deferred part return without rewriting data stays in the slice: managed tabular data stored in the Parquet types the Iceberg specification gives, with field IDs and partition keys as columns ([D44](0044-minimum-technology-stack.md), [D74](0074-reading-and-writing-tabular-data.md)), and the manifest file's segment of a dataset's prefix ([D76](0076-manifest-projection.md)); each dataset's choice of what a failed read check does, and flagged versions, in the persisted schema ([D81](0081-file-revisions-and-read-checks.md)); room for loop frames and their iterations in the persisted schema, and `loop` reserved in expressions. The loop frame's shape in the IR is designed when loops are taken up, while IR version 0 is not frozen ([D41](0041-ir-text-form-round-trip-and-structure.md), [D56](0056-ir-documents-and-identifiers.md)).
- **Taking back.** They follow the first slice; any of them is taken back into it while the slice is built if its schedule leaves room.
- **Amends.** [D29](0029-first-development-slice.md): Kubernetes and the Iceberg projection follow the first slice. [D44](0044-minimum-technology-stack.md): the catalogs and projection by default follow the first slice.

## Consequences

- The slice runs only on Docker.
- External engines read managed data only through the platform until a projection is taken back.
- A file changed outside the platform stops every run that reads it until a new version is written.
- Workflows in the slice have no map and no loops: a node runs once per run or partition, and iteration stays inside a node ([D46](0046-control-flow-constructs.md)).
- A deferred part returns without migrating data or changing a persisted schema or the wire protocol; loops add to the IR, which is additive while IR version 0 is not frozen.

## Rejected alternatives

- Deferring canvas authoring and write-back to text. The IR's text form is shaped by write-back (a strict YAML subset, collections keyed by identifier, deterministic order, stable keys; [D41](0041-ir-text-form-round-trip-and-structure.md)), and the slice settles it together with the IR specification while IR version 0 is not frozen ([D29](0029-first-development-slice.md)).
- Deferring high availability with Kubernetes. Replicas, leader election and failover need no Kubernetes ([D47](0047-control-plane-structure.md)).
- Deferring the sampler and escalation, or only escalation. Units are sized from estimates in the slice, so exhaustion is frequent.
- Offering fail and proceed without acceptance. Cache exclusion and flagging would stay, and every later read of a flagged version would proceed again, uncached.
- Keeping the scope of [D29](0029-first-development-slice.md) and moving the date.

## Follow-ups

- Taking back deferred parts, the manifest projection first.
