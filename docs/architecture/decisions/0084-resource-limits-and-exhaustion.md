# 84. Resource limits and exhaustion

Date: 2026-12-07
Applies to: platform.controlPlane, platform.database, platform.agent, platform.unitRuntime, platform.derivationUnit, platform.maintenanceUnit.commitRecovery, tenantAdmin, workflowAuthor

## Status

Accepted

Amends [31. Execution state model](0031-execution-state-model.md)
Amends [34. Capacity and size](0034-capacity-and-size.md)
Amends [47. Control-plane structure](0047-control-plane-structure.md)
Amends [57. Node-type contract](0057-node-type-contract.md)
Amends [64. Agent protocol](0064-agent-protocol.md)
Amends [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)
Amends [66. Python node interface](0066-python-node-interface.md)
Amended by [86. Memory and CPU of a unit](0086-memory-and-cpu-of-a-unit.md)
Amended by [94. Plugin classes and the values they exchange](0094-plugin-classes-and-the-values-they-exchange.md)
Amended by [99. The product's name and the names derived from it](0099-the-products-name-and-the-names-derived-from-it.md)

## Context

[D47](0047-control-plane-structure.md) sets a unit's request from estimates and declared resources, which act as a floor; [D57](0057-node-type-contract.md) lets a node set its resources in the workflow, gives node types a memory floor and sizes a fused unit by its largest segment; [D34](0034-capacity-and-size.md) caps DuckDB's temporary directory from the unit's allocation; and [D31](0031-execution-state-model.md) keeps resource exhaustion a failure class of its own so that escalation ([S8]({workspace}/documentation#7.8)) can be added. With streamed boundaries, the engines of a unit run together ([D83](0083-streamed-boundaries.md)). Measured with DuckDB 2.0.1 and Polars 2.2.0 in Linux containers under cgroup v2:

- DuckDB's memory limit, threads, temporary directory and its maximum size belong to a database instance, not to a connection; by default the limit is 80% of the container's memory and the maximum 90% of the available disk. Two spilling queries sharing one instance finished in about 8.7 seconds, against 10.6 to 12 seconds for two instances with half the limit each. DuckDB counts only its own memory: beside Polars holding memory, it completed at its share and was killed or stalled at its default.
- DuckDB raises one out-of-memory error at its memory limit and at the maximum of its temporary directory, and deletes its temporary files when the volume fills. Polars fixes its spill budget and thread pool when it is imported, spills only joins, aggregations and sorts, through undocumented environment variables, and, like Python, is killed by the kernel without an error when its other work exceeds the container's memory. The cores a unit uses follow each engine's thread pool, not the number of fused operations.
- A thread sampling the container's working set, its memory net of page cache, and its volume's free space every 50 ms ended an attempt before the kernel or the engine at every exhaustion tried, while page cache alone took the container's raw memory reading to its limit. A completion record reached storage in 22 to 38 ms under that pressure.
- An unprivileged container cannot create child cgroups, and Kubernetes kills a container's processes as a group on cgroup v2 by default. A memory kill is recorded by Docker and Kubernetes; exit code 137 alone also ends a container stopped by hand. Near its limit a container may stall instead of being killed.

## Decision

How each engine in a unit is limited, how a unit's request is formed, what node code sees, how exhaustion is identified and how it is retried.

- **One memory manager per engine.** A unit runs one DuckDB instance shared by all its DuckDB segments, and one Polars budget for its process. Every engine is told its share: DuckDB its memory limit, always set explicitly; Polars its spill budget, set before Polars is imported; eager code through `budget()`.
- **Limits.** A node's memory limit is the value its workflow states, or else the planner's estimate from sizes and its memory class ([D82](0082-stated-memory-classes.md)). An engine takes the highest limit among its nodes, and the limits of its `non_spilling` nodes are summed. A node keeps its limit to itself by running as a unit of its own ([D33](0033-automatic-fusion.md)).
- **A unit's request.** Memory is the sum of the engines' limits, the budgets of each input's reads, each output's writes and the held store ([D94](0094-plugin-classes-and-the-values-they-exchange.md)), the limits of eager nodes, an allowance for each stream that DuckDB reads, which grows with its threads, the memory overheads of the unit's nodes and the runtime's baseline, plus headroom and the sampler's margin ([D86](0086-memory-and-cpu-of-a-unit.md)). CPU is one count for the unit, the highest among its nodes, each node's being the value stated or a pool default ([D86](0086-memory-and-cpu-of-a-unit.md)). Disk for spilling is divided as memory is, after the copies of inputs, the outputs waiting for upload and held data beyond its budget, and sizes the unit's volume.
- **Memory overhead.** A node type's `memory_overhead`, formerly its memory floor, is memory its code holds outside any engine regardless of its data; it is added outside the engines' limits and summed across the unit.
- **Measured.** Once a unit's makeup has been measured, stated limits are kept, and estimated limits share what remains of the measured peak, at the percentile and margin of [D47](0047-control-plane-structure.md).
- **Stated limits.** A workflow may state a node's memory, CPU and disk. A memory limit below the node's overhead is warned about; a single stated limit above the effective ceiling is refused before the run; where a unit's request exceeds the ceiling, the planner splits the unit. Stated limits are never raised, and limits never enter cache keys.
- **Disk.** No engine is given a disk cap of its own: shares of disk size the volume and advise eager code, and DuckDB's maximum temporary directory size is set no lower than the volume.
- **What node code sees.** `budget()` in `shadouf.sdk.nodes` ([D99](0099-the-products-name-and-the-names-derived-from-it.md)) returns the running node's memory, threads, spill directory and spill bytes. It works in eager code and in functions inside plans when they run, and raises during derivation, since a plan depends only on its input contracts and parameter values ([D57](0057-node-type-contract.md)). The SDK's testing module fakes it, and command nodes receive the same values as environment variables. Each engine's budget reaches the unit in the execution part ([D65](0065-unit-specification-and-agent-unit-contract.md)).
- **Requests and limits of containers.** A unit's memory request equals its limit; its CPU has a request and no limit. Pools require cgroup v2.
- **Identifying exhaustion.** One sampler in the runtime reads, every 50 ms, the unit's memory that the kernel cannot reclaim, through the cgroup its own process names, and its volume's free space, and ends the attempt itself as resource exhausted near either limit, recording the resource: for memory at the limit less the sampler's margin ([D86](0086-memory-and-cpu-of-a-unit.md)); for disk past a percentage of the volume or below a minimum free amount, whichever comes first, by default 85% or 256 MiB. Each engine's integration in the SDK, which applies the engine's share, reports the engine's refusal of it as `ResourceExhausted` of memory, proven by a conformance case for each engine; any code may raise it. The runtime inspects no engine's exceptions. The backend's verdict, a memory kill or an eviction, is the fallback, which the agent forwards unclassified with the backend's status ([D65](0065-unit-specification-and-agent-unit-contract.md)). A unit's deadline ends a run that stalls at a limit.
- **Escalation.** When a limit the platform chose is exhausted, by the sampler's verdict, a `ResourceExhausted` or the backend's verdict, the attempt is retried with every platform-chosen limit of that resource in the unit raised: once by default, to the larger of double and any minimum a refusal stated ([D86](0086-memory-and-cpu-of-a-unit.md)), with a retry count of its own, up to the pool's ceilings. A unit whose exhausted limit was stated fails, reporting its peak. Each attempt records its allocation and why it was escalated, and the completion record and the end report carry the exhausted resource. A unit is not split on retry ([D47](0047-control-plane-structure.md)).
- **Pool settings.** The sampler's margin and disk thresholds, escalation's factor and count, and the settings of [D86](0086-memory-and-cpu-of-a-unit.md) are settings of each pool, held by the control plane; those the runtime applies reach it in the execution part.
- **Amends.** [D31](0031-execution-state-model.md): resource exhaustion is escalated, settling [S8]({workspace}/documentation#7.8). [D34](0034-capacity-and-size.md): no engine's temporary directory is capped below the volume, and a unit that exceeds its allocation is escalated. [D47](0047-control-plane-structure.md): stated limits replace estimates rather than acting as a floor, and units are sized as above. [D57](0057-node-type-contract.md): a fused unit's request sums its components, and node types state a memory overhead. [D64](0064-agent-protocol.md) and [D65](0065-unit-specification-and-agent-unit-contract.md): the execution part carries each engine's budget and the sampler's settings, and the completion record and end report the exhausted resource. [D66](0066-python-node-interface.md): the decorator states a memory overhead.

## Consequences

- Engines sharing a unit stay within their shares, and an engine that exceeds its share fails as resource exhausted, not as a task error.
- The resource exhausted is known for every exhaustion, before any kill wherever the sampler is fast enough; which engine or node exhausted it is not.
- A limit the platform underestimated is corrected by one retry, at the cost of the attempt that failed.
- Changing how exhaustion is classified changes the runtime and the control plane, not agents, which forward the backend's status unread.
- A pool on cgroup v1 cannot run units.

## Rejected alternatives

- A memory manager for each segment or query. DuckDB's limit belongs to its instance, and Polars' budget to its process.
- Stated limits as floors. An author could never lower a limit.
- Nodes with different stated limits kept apart in separate segments or units. Segments follow only from fusion ([D32](0032-execution-unit-structure.md)), and an author who wants a limit to cover one node alone runs it as a unit of its own.
- DuckDB given the whole container, as Polars is. DuckDB counts only its own memory, so beside other engines it was killed or stalled.
- A disk cap for each engine. DuckDB spills when its memory fills, so a cap only changes which error appears, and DuckDB's refusal at the cap is its out-of-memory error.
- Exhaustion identified by engines' exceptions. No exception generalizes across engines, and Python and Polars are killed without one.
- Exhaustion identified by exit codes. Exit code 137 also ends a container stopped by hand.
- One process for each engine or node, so that the kernel names what it kills. Kubernetes kills a container's processes as a group, and streamed boundaries would cross processes.
- The container's raw memory reading for the sampler. Page cache alone reached the limit.
- Splitting a unit on retry. Placement never changes during a run.

## Follow-ups

- The syntax of stated limits, with the workflow documents.
- Where a pool's settings are configured, with the configuration of pools.
- The eviction message of backends that limit ephemeral storage, and the default cgroup namespace of container runtimes other than Docker.
