# 83. Streamed boundaries

Date: 2026-12-07
Applies to: platform.controlPlane, platform.unitRuntime, platform.derivationUnit

## Status

Accepted

Amends [57. Node-type contract](0057-node-type-contract.md)
Amends [74. Reading and writing tabular data](0074-reading-and-writing-tabular-data.md)
Amended by [86. Memory and CPU of a unit](0086-memory-and-cpu-of-a-unit.md)
Amended by [88. Testing node types](0088-testing-node-types.md)

## Context

[D57](0057-node-type-contract.md) takes the data handed between a unit's segments to be held whole in memory, sizes a unit by the largest of its segments, rejected assuming that data streams between segments as unconfirmed, and left relaxing the assumption, once measured, as a follow-up. [D74](0074-reading-and-writing-tabular-data.md) holds an input scanned twice in a DuckDB temporary table. Measured with DuckDB 2.0.1, Polars 2.2.0 and pyarrow 26.0.1, passing 305 MB from DuckDB to Polars and back: streaming each boundary peaked at 521 MB in 2.7 seconds, holding each whole in memory at 831 MB in 2.75 seconds, holding each on disk as Arrow IPC at 659 MB in 3.1 seconds, and as uncompressed Parquet at 1,083 MB in 4.25 seconds. DuckDB buffers an Arrow stream it reads outside its memory limit, about 228 MB at 20 threads and 64 MB at one. With several threads DuckDB returns rows in no guaranteed order, and Polars keeps no order of groups unless asked.

In SQL engines only an order stated inside an operator counts: an aggregate or a window sees its input in no order unless it states one. Polars keeps order within one plan. A sort key with ties leaves the order among tied rows undefined, and approximate quantiles vary between runs. Measured further, a boundary streamed from DuckDB through Polars back to DuckDB peaked at 501 MB of private memory at about 305 MB per boundary and at 530 MB at about 3 GB, 1.06 times as much; inputs that the runtime delivers and holds stayed bounded from 20 to 30 million rows.

## Decision

How data passes between the segments of a unit, and what row order the runtime keeps.

- **Streamed or held.** A boundary between segments streams when it has one reader that reads it once; otherwise the runtime holds it until its last reader has read it, in memory up to a budget and on the unit's disk beyond it ([D86](0086-memory-and-cpu-of-a-unit.md)). Derivation names the inputs that a compiled plan scans more than once.
- **Running together.** Segments joined by streamed boundaries run at the same time; a held boundary lets its upstream finish first. Memory is accounted for each component of the unit ([D84](0084-resource-limits-and-exhaustion.md), [D86](0086-memory-and-cpu-of-a-unit.md)).
- **Row order.** The runtime keeps no row order across boundaries: a node whose result depends on order declares its sort key and applies it ([D27](0027-ibis-for-relational-node-definitions.md), [D57](0057-node-type-contract.md)), and the platform's node types declare the order they depend on. The comparison of two tabular items ignores the order of their rows and compares floats within a tolerance.
- **Amends.** [D57](0057-node-type-contract.md): data handed between segments streams or is held by the runtime, and segments joined by streams run together. [D74](0074-reading-and-writing-tabular-data.md): an input scanned twice is held by the runtime.

## Consequences

- A fused unit holds no boundary whole in memory beyond the held store's budget, and finishes sooner.
- A unit's request counts each component at its budget, whichever segments run together ([D86](0086-memory-and-cpu-of-a-unit.md)).
- Results that depend on an undeclared order vary between runs; verification and the SDK's testing module find them ([D7](0007-reproducibility-guarantee.md), [D88](0088-testing-node-types.md)).

## Rejected alternatives

- Every boundary held whole in memory, segments running one after another. At 305 MB it needed about 1.6 times the memory of streaming, and the difference grows with the data.
- Every held boundary on the unit's disk as Arrow IPC, whatever its size. Every held boundary is written and read again, about 13% slower than holding it in memory at 305 MB, and adds a format and disk space to size.
- Row order kept across boundaries. Tabular data has no row order, and every node that depends on order sorts by its declared key.

## Follow-ups

- The tolerance within which the comparison of tabular items holds floats equal ([D69](0069-format-types-and-their-implementations.md)).
