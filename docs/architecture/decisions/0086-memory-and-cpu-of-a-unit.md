# 86. Memory and CPU of a unit

Date: 2026-12-16
Applies to: platform.controlPlane, platform.agent, platform.unitRuntime, tenantAdmin

## Status

Accepted

Amends [47. Control-plane structure](0047-control-plane-structure.md)
Amends [57. Node-type contract](0057-node-type-contract.md)
Amends [64. Agent protocol](0064-agent-protocol.md)
Amends [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)
Amends [74. Reading and writing tabular data](0074-reading-and-writing-tabular-data.md)
Amends [83. Streamed boundaries](0083-streamed-boundaries.md)
Amends [84. Resource limits and exhaustion](0084-resource-limits-and-exhaustion.md)
Amends [85. Reading and writing through implementations](0085-reading-and-writing-through-implementations.md)
Amended by [94. Plugin classes and the values they exchange](0094-plugin-classes-and-the-values-they-exchange.md)
Amended by [96. Describing data and observing contracts](0096-describing-data-and-observing-contracts.md)
Amended by [97. Reading through open](0097-reading-through-open.md)

## Context

[D84](0084-resource-limits-and-exhaustion.md) sizes a unit's memory as the highest, over its phases, of the sum of the limits of the engines running together, plus allowances and overheads, sums the CPU of engines running together, and ends an attempt when its working set passes 85% of the limit or comes within 256 MiB of it. [D83](0083-streamed-boundaries.md) holds a boundary with several readers whole in memory and lets the planner hold one so that a unit fits its ceiling. [D85](0085-reading-and-writing-through-implementations.md) leaves open how the memory that `open` and `encode` hold is bounded and counted. Measured with DuckDB 2.0.1, Polars 2.2.0 and pyarrow 26.0.1 in Linux containers under cgroup v2, on units that read 20 million rows, join, aggregate, run eager code and write through `encode`:

- Phases set the request only where reading dominated: a later phase exceeded its own terms by up to 1.66 times. Every unit's peak stayed within the sum of its components' budgets except where memory lay outside every component's count: Polars held its join's sample of the input, 434 MiB, without copying it and outside its budget; an eager node's working copies exceeded its input by 214 MiB; DuckDB kept Arrow input alive outside its limit while aggregating per key, 659 to 740 MiB above a plain scan.
- Memory outside every component, the headroom a unit needs, stayed within max(384 MiB, 0.40 × the components' budgets) for units running eager code and max(384 MiB, 0.10 × the budgets) for the rest, except for the per-key DuckDB aggregation and for an eager node whose input width was estimated from Parquet footers, which undercount string data 1.5 times; both completed after one escalation.
- A sampler margin taken from that headroom ended an escalated attempt 56 MiB below its limit that would have completed; the largest rise between two samples 50 ms apart was 125 MiB. With the margin added above the headroom, the sampler ended every attempt that exceeded its request before the kernel did, and none that stayed within it.
- The working set includes active page cache: DuckDB's spill files read back took it past the sampler's threshold in runs that completed without a kill, while memory less its active and inactive file pages did not. The kernel invokes the OOM killer only when usage at the limit cannot be reduced, and page cache can be.
- pyarrow's default allocator kept memory pyarrow had freed: a unit peaked at 1,064 MiB against 578 MiB with pyarrow on jemalloc, and returning freed pages at once lowered later phases further.
- pyarrow's dataset scanner queues up to 1 GiB of batches before pausing for a stalled consumer. A reader that reserved bytes before reading each row group and before decoding each batch stayed within budgets of 32 to 128 MiB under a consumer stalled 100 ms per batch, within 1.2 times the scanner's time in five of six cases.
- A held boundary kept in memory up to 64 MiB and written beyond it to an Arrow IPC file, read back through a memory map, kept its own memory at its budget as its data grew by half; the unit's peak grew 5 to 13% when DuckDB, Polars or both at once read it, against about 1.4 times held whole in memory, with no consistent cost in time.
- Polars' sources run ahead of a slow consumer by an amount that grows with its threads. With the runtime's input to Polars waiting while Polars' output queue was full, the run-ahead stayed fixed as the input tripled, at 2, 4 and 8 threads, and two such waits at once completed.
- Units used 1.25 to 2.8 cores on average where summing their engines' threads would request 4.
- DuckDB's spilling operators need a minimum of memory per thread, which DuckDB documents as 125 MB: at 256 MB and 4 threads sorts and windows failed that completed at one and two threads, while 128 MB per thread completed every spilling form at 2 to 8 threads and 20 million rows. At one thread the global exact distinct count holds its whole state, where at two it spills.
- An as-of join over a stream, whose rows DuckDB estimates at one, was planned as a nested loop: over 30 million facts and 7.5 million dimension rows it filled a spill cap of 19 GB at one and two threads and was killed at four. With `asof_loop_join_threshold` at 0, over 20 million facts and 5 million dimension rows, it ran as an as-of join and completed at one, two and four threads.

## Decision

How a unit's memory and CPU are requested and bounded, how exhaustion is detected and retried, and what the runtime and implementations do to stay within their budgets.

- **Every component bounded.** Each component of a unit, each engine, each call of `open` or `encode`, the held store and eager code, keeps its memory within a budget whatever the size of its data and the speed of its consumer. The request counts each component at its budget; memory that no component counts falls in the headroom.
- **The memory request.** A unit's memory limit is its managed memory, plus headroom, plus the sampler's margin: managed + max(minimum, factor × managed) + margin. Managed memory is the sum, without phases, of each engine's limit, the budget of each `open` and `encode` call and of the held store, each eager node's limit, DuckDB's allowance for each stream it reads, its nodes' memory overheads and the runtime's baseline. The factor is one value for a unit that runs eager code and another for the rest. A limit a workflow states replaces only its node's estimate within managed memory, and the headroom and the margin are added to it; the planner checks the whole limit against the ceiling. A first attempt's estimate is a conservative guess that one escalation recovers when it falls short; measured peaks calibrate later runs ([D47](0047-control-plane-structure.md)).
- **CPU.** A unit has one CPU count: the highest among its nodes, each node's being the value its workflow states or a pool default. The runtime sizes every component's threads from it, those of the engines, of `open` and `encode` and of its own pools, and measured average use calibrates it. DuckDB alone takes the lower of the unit's CPU count and its memory limit divided by a per-thread minimum, and never fewer than 2 threads, even on a unit whose CPU count is 1.
- **The sampler.** It reads the unit's memory that the kernel cannot reclaim, memory.current less the active and inactive file pages of the cgroup its own process names, and ends the attempt as resource exhausted when that reaches the limit less the margin, when the headroom is used up.
- **Escalation.** A refusal may state the minimum it needs. A retry raises every platform-chosen limit of the exhausted resource to the larger of double and that minimum, up to the pool's ceilings; an attempt whose stated minimum exceeds the ceilings fails, naming the item and the minimum.
- **Engine libraries.** Before any engine is imported, the runtime makes jemalloc pyarrow's memory pool and sets the jemalloc of pyarrow, DuckDB and Polars to return freed pages at once, and presets the process-wide limits of every engine library it ships. It sets DuckDB's `asof_loop_join_threshold` to 0, so that an as-of join is never planned as a nested loop on an estimate. Values set for the whole unit reach code as environment variables; a node's own limits stay behind `budget()` ([D84](0084-resource-limits-and-exhaustion.md)).
- **Reading and writing within a budget.** Every function of an implementation receives its memory and threads in its request, of the type that `budget()` extends with its spill fields ([D94](0094-plugin-classes-and-the-values-they-exchange.md)). `open` stays within its budget whatever the size of the data and the speed of its consumer; where the smallest part of an item that it must hold at once exceeds its budget, `open` refuses as `ResourceExhausted` when it reaches that item, stating the minimum it needs ([D97](0097-reading-through-open.md)). `encode` stays within its budget by closing the least recently used file and continuing its partition in another, refusing only where one batch cannot be staged. Neither reports its memory; the SDK's testing module checks that an implementation stays within the budget it is given.
- **Held data.** The runtime holds a boundary that several readers read, or an input that a compiled plan scans more than once, in memory up to a budget, writing the rest to the unit's disk as an Arrow IPC file that it reads back through a memory map. What exceeds the budget is sized with the unit's disk ([D84](0084-resource-limits-and-exhaustion.md)). Eager code that needs several passes holds its data itself ([D80](0080-forms-of-node-code.md)).
- **Polars.** The runtime's inputs to a Polars segment wait while the segment's output queue is full, and Polars' threads are capped by a pool setting.
- **Pool settings.** The headroom's minimum and both factors, the sampler's margin, the baseline, the factors by operation that turn decoded sizes into memory ([D96](0096-describing-data-and-observing-contracts.md)), DuckDB's batches per stream and its minimum memory per thread, the default budgets of reads, writes and the held store, and Polars' thread cap are settings of each pool, with defaults of 384 MiB for the headroom's minimum, 0.40 and 0.10 for its factors, 128 MiB for the margin, 128 MB per DuckDB thread and 8 threads for Polars; those the runtime applies reach it in the execution part ([D65](0065-unit-specification-and-agent-unit-contract.md)).
- **Amends.** [D47](0047-control-plane-structure.md): the planner sizes a unit as set out here, without phases, its CPU one count calibrated from average use, and splits a unit that exceeds its ceiling. [D57](0057-node-type-contract.md): a fused unit's memory and CPU are as set out here. [D64](0064-agent-protocol.md): the end report carries the minimum a refusal stated. [D65](0065-unit-specification-and-agent-unit-contract.md): the execution part carries the budgets of reads, writes and the held store, the unit's CPU count, Polars' thread cap and the sampler's margin, and the completion record the minimum a refusal stated. [D74](0074-reading-and-writing-tabular-data.md): an input scanned twice is held by the runtime's held store. [D83](0083-streamed-boundaries.md): held data beyond its budget goes to the unit's disk, and no boundary is held so that a unit fits its ceiling. [D84](0084-resource-limits-and-exhaustion.md): the request, CPU, the sampler, escalation and pool settings as set out here. [D85](0085-reading-and-writing-through-implementations.md): `open` and `encode` are bounded and counted as set out here.

## Consequences

- No component the platform runs can take a unit past its request for lack of a bound; memory that no component counts is covered by the headroom or recovered by one escalation.
- First attempts request more than they use, 1.25 to 3.6 times in the units measured; calibration narrows later runs.
- A unit's limit lies one margin above the point where the sampler ends it, so the sampler classifies an exhaustion before any kill wherever memory rises less than the margin between two samples.
- Held data costs disk where it exceeds its budget, and no memory beyond the budget.
- Polars may use fewer threads than a large unit's CPU count.
- `encode` writes more, smaller files where an output's partitions exceed what its budget holds open.
- A read whose smallest part exceeds the pool's ceilings fails, with the item and the minimum named.

## Rejected alternatives

- The request as the highest sum over phases. Phases bounded the request only where reading dominated, and engines, eager code and functions inside plans may use any library at any time.
- DuckDB and Polars segments in separate units. Eager code may use either library, and an intermediate between two units took 1.5 to 1.8 times as long as one fused unit of about 8 seconds.
- One reservation pool shared by every component. Components that cannot shrink keep their reservations, and the others wait on them.
- A term of its own for each kind of memory outside the components, such as Polars' join sample or eager working copies. Each depends on an engine's version or on the node's code; the headroom covers them, and escalation what exceeds it.
- The sampler's margin taken from the headroom. It ended an escalated attempt that would have completed.
- The working set for the sampler. Page cache the kernel reclaims took it past the threshold in runs that completed.
- CPU summed over the engines running together, or over every component's threads. A unit's components hand one stream between them; units used 1.25 to 2.8 cores where the engines' sum was 4.
- Every held boundary whole in memory. It grows with its data, and an underestimate is not recovered by one doubling.
- A boundary held so that a unit fits its ceiling. Without phases, holding lowers no request.
- Retries that only double. A unit of data more than twice the budget fails again.
- Budgets for `open` and `encode` read from a context, as node code reads `budget()`. Several calls run at once with their own budgets, and worker threads do not inherit the caller's context.
- Memory reports from implementations. Calibration uses the unit's peak, and pyarrow's Parquet readers accept no memory pool of their own.
- pyarrow's default memory pool. It kept memory pyarrow had freed, which the sampler counts.
- DuckDB's threads set from the CPU count alone. A unit given many threads and a small estimate of memory falls below DuckDB's minimum per thread.
- DuckDB at one thread where memory is short. At one thread the global exact distinct count does not spill.

## Follow-ups

- Measuring Polars' run-ahead again once Polars bounds the morsels its sources produce ([Polars #26432](https://github.com/pola-rs/polars/issues/26432)), keeping the input wait and the thread cap only where still needed.
- Sorting an output by partition before `encode`, so that it holds one file open.
- The factor of 0.10 where it exceeds the minimum, and Polars' thread cap above 8 threads, which were not measured.
- Widths of string data in estimates, which Parquet footers undercount.
