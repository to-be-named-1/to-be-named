# 82. Stated memory classes

Date: 2026-12-07
Applies to: platform.webApp, platform.controlPlane, platform.unitRuntime, platform.derivationUnit

## Status

Accepted

Amends [27. Ibis for relational node definitions](0027-ibis-for-relational-node-definitions.md)
Amends [34. Capacity and size](0034-capacity-and-size.md)
Amends [57. Node-type contract](0057-node-type-contract.md)
Amends [58. Behavior follows properties](0058-behavior-follows-properties.md)
Amends [66. Python node interface](0066-python-node-interface.md)

## Context

[D34](0034-capacity-and-size.md) gives every node a memory class, `fixed`, `spilling` or `non_spilling`, which decides what the planner's estimate constrains ([D47](0047-control-plane-structure.md)). [D57](0057-node-type-contract.md) derives it from the compiled query of an Ibis or SQL plan, from the operators that DuckDB spills ([D27](0027-ibis-for-relational-node-definitions.md)), defaults it to `non_spilling` for every other node, lets a node type state it as a hint, and leaves deriving it for Polars plans as a follow-up. Measured on DuckDB 1.5.6 and 2.0.1 under a limit of 256 MB, joins, aggregations over many groups, distinct counts, sorts, numbering and running windows, pivots over fixed columns and ordered `FIRST` spilled, while ordered `ARRAY_AGG`, ordered `LISTAGG` and `median` ran out of memory. Polars 2.2.0 spills joins, aggregations and sorts only through undocumented environment variables, and its physical graph labels memory-intensive steps through an unstable interface; DuckDB's `EXPLAIN` over empty tables prunes the plan on their empty statistics. Whether a plan spills thus depends on the engine, the function and the engine's version. On DuckDB 2.0.1 it also depends on the threads: the global exact distinct count holds its whole state at one thread and spills at two or more, and DuckDB never runs below 2 threads in a unit ([D86](0086-memory-and-cpu-of-a-unit.md)).

## Decision

Who states a node's memory class, and where it is required.

- **Stated.** A node type states its memory class, as its author tested it: its behavior under a memory limit at the lowest thread count the runtime gives its engine. It is the node's class, not a hint, for plans and eager code alike, and every node type's document holds it, whatever its language; readers require it when they read code as node types.
- **Code nodes.** A code node's memory class is `non_spilling`: like a node type's version, the class is stated only by node types, and readers ignore it when they read code as code nodes ([D66](0066-python-node-interface.md)).
- **A wrong class.** Peaks measured for each unit makeup calibrate its estimates ([D47](0047-control-plane-structure.md)), and escalation catches an underestimate ([D84](0084-resource-limits-and-exhaustion.md)). Nothing is refused or reported when measurements differ from a stated class.
- **Amends.** [D27](0027-ibis-for-relational-node-definitions.md), [D34](0034-capacity-and-size.md), [D57](0057-node-type-contract.md) and [D58](0058-behavior-follows-properties.md): a node's memory class is stated by its node type, set for code nodes and refined by measurement, never derived. [D66](0066-python-node-interface.md): the decorator states a published node type's memory class rather than a hint.

## Consequences

- Every published node type carries the class its author tested, which users who cannot test it rely on.
- A node type's document needs its author to test the node once under a memory limit.
- A code node is estimated conservatively until measurements refine its estimate.

## Rejected alternatives

- A class derived from each plan, from its compiled SQL or from Polars' physical graph. Spilling depends on the engine, the function and its version, Polars labels its graph through an unstable interface, and every engine version would need a measured table of operators.
- A class derived from DuckDB's `EXPLAIN` over empty tables. The optimizer prunes the plan on their empty statistics.
- A class required on every node, code nodes included. A code node's author runs it in their own workflow, where measurement refines its estimate.
- A class optional everywhere, with a default. A published node type's author would never be asked, while its users cannot test it.
- A report when measurements differ from a stated class. Whether runs show this reliably is not established.

## Follow-ups

- Deriving memory classes from plans, with a measured table of operators for each engine version.
- A helper in the SDK's testing module that measures a node's memory class, running it at the lowest thread count the runtime gives its engine.
- Memory overheads and GPUs on SQL node types, once SQL plans are integrated.
