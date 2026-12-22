# 27. Ibis for relational node definitions

Date: 2026-10-11
Applies to: platform.unitRuntime

## Status

Accepted

Amends [25. Processing engines and runtimes](0025-processing-engines-and-runtimes.md)
Amended by [47. Control-plane structure](0047-control-plane-structure.md)
Amended by [57. Node-type contract](0057-node-type-contract.md)
Amended by [59. Column lineage](0059-column-lineage.md)
Amended by [82. Stated memory classes](0082-stated-memory-classes.md)

## Context

**Ibis adopted, DuckDB kept** (D27). Ibis is a dataframe API that compiles to engines, not an engine. Replacing DuckDB with Ibis's Polars backend was rejected because it loses DuckDB's spilling of large joins and aggregations to disk. Ibis moves operations such as fill-forward and pivots from "Polars, never pushed down" to "pushable", and gives Python authors a pushdown-capable code node in v1.

**Ibis first for every built-in relational node** (D27, amended). One engine for the palette means one memory manager, one spilling model, one in-process conformance column and default eligibility for pushdown. Builtin and vectorized UDFs let fuzzy matching and parsing stay in Ibis. Using Ibis's Polars backend instead was rejected: Polars does not document spilling of operator state, and its semantics are further from the SQL warehouses that conformance compares against.

**The spike** (D27). Two tracks classified 43 candidate built-in nodes, ran them on DuckDB under fixed memory limits, compiled them for Postgres and Snowflake and reviewed the Ibis project (#115, by Nour and Ahmed). Almost every variant is a portable Ibis expression. Accent stripping, Jaro-Winkler similarity, JSON in a column and hashing with `md5` need an engine function, since Ibis has no portable operation for them; keyed tokenization as standard HMAC needs a PyArrow function, since DuckDB 2.0.1 has no `hmac`; exponential smoothing and an accumulation that resets at a threshold were written in Polars. A running sum clamped at zero has a window form. The plain window form of smoothing overflows after about a thousand rows, and the reset has no window form.

**What spills on DuckDB 2.0.1** (measured under fixed limits). `PIVOT` uses filtered aggregates up to 20 values and lists above, and both spill; filtered pivots need a minimum memory per thread that grows with their columns, and disk that grows with them. Ordered `FIRST` and `LAST` and unordered lists spill. Ordered string concatenation and ordered list collection write part of their state to disk but still need memory that grows with their data. Exact quantiles do not spill. A sort on 2.0.1 can go external only while no thread has finished its run in memory, so more memory can make it fail; the fix ([DuckDB #28003](https://github.com/duckdb/duckdb/pull/28003)) is not in 2.0.1.

**The Ibis project** (reviewed 2026-12). Release 12.0.0, of 2026-02-07, is the latest, where major releases had come every three to eight months; commits continue at a lower rate, most of them by one person, and its primary sponsor has wound down. Ibis bounds neither DuckDB nor sqlglot from above, and its own DuckDB backend fails on DuckDB 2.0.1 for several calls, with fixes open upstream. Compiling is unaffected: compiling an expression needs no backend, and the platform runs compiled SQL on its own DuckDB connection ([D63](0063-python-node-sdk.md)).

**The warehouses** (compiled for both, run on small data). Postgres counts the days between two timestamps as elapsed days where DuckDB and Snowflake count calendar boundaries, computes approximate quantiles and distinct counts exactly, needs an extension installed for string similarity, and lacks several functions DuckDB has. Snowflake returns an ordered `first` as VARIANT text and the mean of integers with six decimals, which the casts at boundaries bring back to the contract's types ([D74](0074-reading-and-writing-tabular-data.md)); it fails Ibis's `range` inside a flattening, names string similarity otherwise and on another scale, and draws other rows than DuckDB for a seeded sample. What these differences require is settled before pushdown ([S28]({workspace}/documentation#7.27)).

The reasoning on one definition per built-in node, in [D25](0025-processing-engines-and-runtimes.md), and on Go for the control plane and the agent, in [D44](0044-minimum-technology-stack.md), also cites this decision.

## Decision

Built-in relational nodes are defined as **Ibis** expressions rather than as hand-written portable SQL. Ibis compiles each expression into the dialect of the engine that runs it: DuckDB inside an execution unit, or the warehouse when the node is pushed down. Ibis is an API above the engines, not an engine; DuckDB remains the in-process engine. The same API is offered from the first release as a code node for Python authors whose transformations should be eligible for pushdown, which [D25](0025-processing-engines-and-runtimes.md) had deferred.

- **Amends.** [D25](0025-processing-engines-and-runtimes.md). The split between built-in nodes becomes Ibis, eligible for pushdown, and Polars, in-process only. The SQL group of [D25](0025-processing-engines-and-runtimes.md) is replaced by the Ibis group.
- **Ibis group.** Every built-in node that can be expressed as an Ibis expression. This includes operations previously assigned to Polars because they are awkward in portable SQL, such as fill-forward and fill-backward through window functions, pivots and date arithmetic, so less data needs to be extracted from a warehouse. The final assignment of each node is made when the built-in palette is designed.
- **Ibis first.** Ibis on DuckDB is the engine for every built-in relational node, and Polars is an exception rather than half of the palette. Built-in node types whose work is fitting a model, such as synthetic minority sampling, wrapper and embedded feature selection and tuning, are eager node types with their library in their image ([D57](0057-node-type-contract.md), [D63](0063-python-node-sdk.md)). A built-in node is implemented by the first of four tiers that can express it: a portable Ibis expression, eligible for pushdown to every supported dialect; an Ibis expression calling a native backend function through a builtin UDF, such as DuckDB's string-similarity functions, eligible for pushdown only to dialects that declare an equivalent; an Ibis expression with a vectorized PyArrow UDF, in-process only but still inside the DuckDB segment, so that the surrounding joins and aggregations keep spilling to disk; and, by justified exception, a Polars implementation. Fuzzy matching and complex parsing therefore move to the Ibis tiers.
- **Polars group.** Reduced to justified exceptions, chiefly logic in which each row depends on the result computed for the previous row, which window functions cannot express and Ibis does not support through recursive queries. A running sum clamped at zero has a window form and is a portable expression; an accumulation that resets at a threshold has none and is a Polars exception; exponential smoothing is such a recursion, whose plain window form overflows, and its tier is chosen when the palette is designed. Code nodes are unchanged: Ibis, Polars and pandas are all supported.
- **Order and spilling.** Since SQL engines have no row order, every node whose result depends on order declares a sort key. A node's memory class is that of the form it is written in, as tested, which its node type states ([D34](0034-capacity-and-size.md), [D82](0082-stated-memory-classes.md)).
- **One definition.** The Ibis expression is the single definition of a node; compiled SQL is derived from it. Engine segments are preserved, since a chain of Ibis nodes compiles to a single query.
- **Conformance.** The conformance matrix is retained ([CORE 1.12]({workspace}/documentation#3)). Where Ibis does not support an operation on a backend, the node declares that dialect unsupported and is not pushed down to it.
- **Versioning.** An Ibis upgrade can change compiled SQL, so the Ibis version forms part of the node version and is pinned in the node's image. The runtime moves to the DuckDB release that fixes the sort that more memory can fail.
- **A core dependency.** Ibis is used only to compile: execution runs none of its backends ([D63](0063-python-node-sdk.md)), and images pin Ibis and sqlglot exactly. Vendoring Ibis and sqlglot is the exit path should upstream stop releasing for the versions the platform needs.
- **Lineage.** Column-level lineage of these nodes is derived from their compiled SQL ([D10](0010-where-column-level-lineage-stops.md), [D59](0059-column-lineage.md)).
- **Compilation.** Ibis compiles in the data plane, in Python, in the derivation units that hand compiled plans to execution units ([D57](0057-node-type-contract.md)). The planner needs only to know whether a node is eligible for pushdown and which dialects it supports, so the choice of control-plane language is not constrained; Go was chosen ([D44](0044-minimum-technology-stack.md)).
- **Condition.** Met by the spike (#115, by Nour and Ahmed), which classified each candidate built-in node into the four Ibis-first tiers, giving the Polars exceptions above; ran the nodes on DuckDB, including joins, aggregations, sorts and windows larger than memory under a fixed memory limit; checked that they compile for Postgres and Snowflake, with execution against those warehouses following pushdown ([D29](0029-first-development-slice.md), [S28]({workspace}/documentation#7.27)); reviewed the maintenance and release practices of the Ibis project; found which forms spill; and reported the coverage gaps before the palette is designed. Each node's tier is assigned when the palette is designed.
- **Spilling forms.** Asked of the spike by [D47](0047-control-plane-structure.md). The palette writes each node in a form that streams or spills where one exists: windows for the first or last value by key, for string concatenation and for exact quantiles; a sorted list of records for ordered list collection; and for pivots, filtered aggregates up to 20 columns and the list-based form above. A form with no such alternative states `non_spilling`. A pivot over values discovered at run time is two nodes, the second pivoting over the values the first found.
- **Deferred.** Checking that the palette also compiles on Ibis's PySpark backend is deferred until a Spark engine is taken up ([D25](0025-processing-engines-and-runtimes.md)).

## Rejected alternatives

- Replacing DuckDB with Ibis's Polars backend for local execution. DuckDB documents out-of-core grouping, joining, sorting and windowing, while Polars' streaming engine processes data in batches without documented spilling of operator state; Ibis on DuckDB compiles to SQL, the same path used for Postgres and Snowflake, which eases conformance; and DuckDB is Ibis's default and most complete backend. The objection that Polars is present in any case no longer applies once built-in nodes are Ibis first.
- Replacing Ibis, by sqlglot's expressions or by DuckDB's relational API transpiled with sqlglot. Python authors' Ibis plans would lose their interface, and DuckDB SQL transpiled for Postgres gave the same results for 31 of 45 queries, against 38 for Ibis's own Postgres compiler.
- Vendoring Ibis and sqlglot now. The platform would maintain a copy and take upstream's fixes by hand before there is a need.
- Recording each node's tier in this decision. Every change of tier would amend it; the palette holds the tiers.

## Follow-ups

- Vendoring Ibis and sqlglot, and what triggers it, should upstream stop releasing for the versions the platform needs.
- PySpark compile check, deferred until a Spark engine is taken up.
