## Roadmap

Phasing is recorded here only; the rest of the documentation describes the target architecture.

### First development slice

Development begins with the slice set by [D29]({workspace}/decisions/Platform#29):

- The tabular dataset family ([D17]({workspace}/decisions/Platform#17)).
- The single-machine container deployment.
- In-process execution with Ibis on DuckDB, with Polars by justified exception and for code nodes ([D25]({workspace}/decisions/Platform#25), [D27]({workspace}/decisions/Platform#27)).
- The canvas and round-tripping to text in git ([CORE 1.1](03-capabilities-core.md), [CORE 1.6](03-capabilities-core.md)).
- The pull-based agent in every deployment ([D22]({workspace}/decisions/Platform#22), [D29]({workspace}/decisions/Platform#29)).
- Control-plane replicas with leader election, and agent replicas that adopt each other's attempts ([D40]({workspace}/decisions/Platform#40), [D47]({workspace}/decisions/Platform#47), [D89]({workspace}/decisions/Platform#89)).
- Tenant and project isolation on every access path ([D30]({workspace}/decisions/Platform#30)).

![](embed:containers-first-slice)

### After the first slice

From [D29]({workspace}/decisions/Platform#29): the other five dataset families, HPC agents and cloud batch, warehouse pushdown with connection policy, and the remaining deployment topologies. From [D89]({workspace}/decisions/Platform#89): Kubernetes, the Iceberg and manifest projections, control flow beyond run rules with conditions, what a failed read check does other than fail, built-in node types beyond those the slice's workflows need, and configuring the settings of pools; any of them is taken back into the first slice while it is built if its schedule leaves room. The license is chosen before the first public release or the first external contribution, whichever comes first ([D5]({workspace}/decisions/Platform#5)).

The model tags as Later the elements the first slice does not build or use: the CLI, the session unit, the command unit and the maintenance unit's publication, projection, integrity check, restore and acceptance jobs; the Kubernetes cluster, the Iceberg catalog, the HPC scheduler, the cloud batch service, warehouses, the lakehouse catalog, notification channels and the CI system.

### Phasing set by decisions

- Comments are not preserved on canvas write-back in the first slice ([D44]({workspace}/decisions/Platform#44), [CORE 1.6](03-capabilities-core.md)).
- A Python SDK for authoring workflows, which generates IR in one direction, follows the first slice ([D41]({workspace}/decisions/Platform#41)).
- The first slice targets 10,000 task runs per run ([D43]({workspace}/decisions/Platform#43), [CORE 2.3](03-capabilities-core.md)).
- The backend and region of every attempt, and the location of every artifact, are recorded from the first release ([D26]({workspace}/decisions/Platform#26), [CORE 2.21](03-capabilities-core.md)).
- Six dataset families are supported in the first release; the first development slice supports the tabular family only ([D17]({workspace}/decisions/Platform#17), [D29]({workspace}/decisions/Platform#29), [CORE 6.15](03-capabilities-core.md)).
- In the first development slice no engine reads or writes a storage kind in place: the files connector lists no engines, so implementations deliver every input through `open` and write every output in a hub's form through `encode`, copies on the unit's disk serve only item forms, and `open` receives the columns each plan needs, without predicates or row limits ([D74]({workspace}/decisions/Platform#74), [D85]({workspace}/decisions/Platform#85), [D97]({workspace}/decisions/Platform#97)).
- Scope is enforced on every access path from the first slice ([D30]({workspace}/decisions/Platform#30), [CORE 7.1](03-capabilities-core.md)).
- The first release targets Postgres and Snowflake for pushdown, after the first development slice ([D25]({workspace}/decisions/Platform#25), [D29]({workspace}/decisions/Platform#29), [DE 2.1](04-capabilities-de.md)).
- Iceberg metadata is projected after the first slice, and the manifest projection follows it too ([D42]({workspace}/decisions/Platform#42), [D76]({workspace}/decisions/Platform#76), [D89]({workspace}/decisions/Platform#89), [DE 3.1](04-capabilities-de.md)).
- In the first slice, workflows use run rules with conditions; map, loops, carried state, switch and branch joins follow it ([D46]({workspace}/decisions/Platform#46), [D89]({workspace}/decisions/Platform#89)).
- In the first slice, a failed read check fails the read; holding and reporting and proceeding follow it, and a dataset that declares them is refused ([D81]({workspace}/decisions/Platform#81), [D89]({workspace}/decisions/Platform#89)).
- In the first slice, the palette holds the built-in node types its workflows need ([D27]({workspace}/decisions/Platform#27), [D89]({workspace}/decisions/Platform#89)).
- In the first slice, each setting of a pool takes one value, its default where the record gives one ([D84]({workspace}/decisions/Platform#84), [D86]({workspace}/decisions/Platform#86), [D89]({workspace}/decisions/Platform#89)).
- Family extension points are internal in the first release ([D17]({workspace}/decisions/Platform#17), [S12](07-open-items.md#7.12)).
- Asset-based reconciliation works within a single project in the first release ([D24]({workspace}/decisions/Platform#24)).
- IR version 0 is not frozen: its format changes without migrations until IR version 1, the first frozen version, which is in place before any external user commits IR to git ([D41]({workspace}/decisions/Platform#41), [D56]({workspace}/decisions/Platform#56), [design agenda](09-design-agenda.md)).

### Beyond

Phasing beyond the first slice, from v1 to v2 and whether and when a hosted control plane is operated, is an item of the [design agenda](09-design-agenda.md).

Once code exists, a check is added that the control plane's component groups match its Go package trees.
