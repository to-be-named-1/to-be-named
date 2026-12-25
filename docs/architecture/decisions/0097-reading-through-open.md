# 97. Reading through open

Date: 2026-12-25
Applies to: platform.unitRuntime

## Status

Accepted

Amends [51. Adoption of existing data](0051-adoption-of-existing-data.md)
Amends [62. Source reads and publication](0062-source-reads-and-publication.md)
Amends [63. Python node SDK](0063-python-node-sdk.md)
Amends [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)
Amends [70. Connectors and storage kinds](0070-connectors-and-storage-kinds.md)
Amends [72. Contracts, probes and drift](0072-contracts-probes-and-drift.md)
Amends [74. Reading and writing tabular data](0074-reading-and-writing-tabular-data.md)
Amends [85. Reading and writing through implementations](0085-reading-and-writing-through-implementations.md)
Amends [86. Memory and CPU of a unit](0086-memory-and-cpu-of-a-unit.md)

## Context

[D85](0085-reading-and-writing-through-implementations.md) has an implementation's `open` deliver its items' data in its type's hub, an Arrow C stream for tables ([D74](0074-reading-and-writing-tabular-data.md)), and [D86](0086-memory-and-cpu-of-a-unit.md) bounds it by a budget. [D74](0074-reading-and-writing-tabular-data.md) casts delivered data to the contract's types, passes a hint of batch size, lets Polars plans supply selections when they run, and checks a delivered input against its stream's schema; [D72](0072-contracts-probes-and-drift.md) and [D65](0065-unit-specification-and-agent-unit-contract.md) compare the hash of the contract found with the one expected, and catch a declared mismatch before anything is read. An Arrow stream has one schema for all its batches, while the files of one artifact or source may hold different columns and types, and a file may lack a partition key that only its path holds ([D51](0051-adoption-of-existing-data.md)).

Measured with pyarrow 26.0.1, Polars 2.2.0, DuckDB 2.0.1 and Ibis 12.0.0:
- **Files that differ.** One generator of batches over files with different columns and types, each batch with its file's columns and the runtime filling and casting each, gave the same rows in pyarrow, DuckDB and Polars as DuckDB's reading by name. An error's class is lost through the Arrow C interface, and is kept when the runtime holds the error itself.
- **Columns.** DuckDB's Arrow scan names the columns a query needs through its source class `ArrowStreamSource` (absent in release 1.5.6), as Polars does through `register_io_source`. On real tables in an S3-compatible store, nine Ibis-compiled queries read 1.3 to 21.3% of the bytes with the columns named, 3.3 to 43 times as fast, with the same rows; 1,000 random plans gave the same rows as reading every column. A batch with a row count and no columns keeps its count through pyarrow and Polars, while DuckDB refuses it.
- **Batch size.** DuckDB at four threads held four to six batches of a stream: 7.2 MB at 8,192 rows and 95.2 MB at 131,072 rows for 20 columns, 39.8 and 419.6 MB for 106 columns. Sized from a target of 16 MiB divided by a row's width, the batches DuckDB held over four real tables stayed between 60.9 and 74.3 MB, against 90.1 to 419.6 MB at a fixed number of rows, in the same time. A slice keeps alive the memory it was cut from: 8,192 rows cut from a Polars frame kept 401.7 MB in memory.
- **Conversions.** pyarrow's cast converts text to numbers and dates where the text holds them and raises otherwise, keeps every value of a widening and raises where a narrowing would change one; it turns a 64-bit float too large for 32 bits into infinity without an error. DuckDB and pyarrow leave partition keys out of the files they write in partition folders; Polars writes them in.
- **Memory of formats read whole.** Parsing 183 MB of JSON into an 85 MB table took 1,269 MB at its peak, whether the table was then held in memory or on disk.

## Decision

What `open` receives and gives, and what the runtime does with each batch before an engine or eager code receives it.

- **One call over files that differ.** One call of `open` reads one artifact or source ([D95](0095-storage-access-of-implementations.md)) under its contract: the artifact's own, or the source's combined or declared one. Each batch has the columns its file has, in the types the file states or, where it states none, the contract's; `open` undoes its own storage mapping. An artifact or source without files is not opened.
- **Batches with their item.** `open` is a generator of record batches, each paired with the item it comes from, one of the call's own. The runtime closes it at the end or when it has enough; batches already given stay valid. An error may come at any time, from the call itself too, and keeps its class, since the runtime holds the error rather than taking it back through the engine. `open` returns no contract.
- **Columns.** The request names the columns to read, never none, every column by name where nothing is left out. `open` gives at least these, as far as a file has them; a file that has none of them gives its rows as batches with a row count and no columns; where an artifact's contract has none of them, the runtime asks for any one. Only top-level columns are named. Both engines name the columns they need when a query runs, Polars through its interface for Python sources and DuckDB through its source class for Arrow streams, which also states the row count; where a DuckDB release lacks that class, every column is read. Eager code, and an input the runtime holds because a plan scans it twice, get every column.
- **Batch size.** The request states the most rows a batch may hold, which the runtime chooses from a target in bytes divided by a row's width, up to a fixed number of rows; it counts each batch's rows and raises an error naming the implementation where there are more. An implementation reads in pieces no larger than that from the start, and copies what it must cut from something larger, since a slice keeps the whole in memory.
- **What the runtime does with each batch.** It drops the columns not asked for; fills a missing nullable column with nulls, and a partition key column the file lacks with its item's partition value, which may itself be null; converts every column to the contract's types and checks the nulls the contract forbids ([D96](0096-describing-data-and-observing-contracts.md)); and hands one Arrow stream to the engine. Where the dataset's declaration states a column's type, the column is converted to it from whatever the files hold, text to numbers included; an integer, a decimal or a time unit that would lose part of a value is an error, as is a finite number that would become infinite ([D74](0074-reading-and-writing-tabular-data.md)). Where no type is declared, the files' types, combined as [D96](0096-describing-data-and-observing-contracts.md) sets out, are widened only.
- **Mismatches.** A missing required column, a value that cannot be converted or a null the contract forbids raises an error naming the item and the column, and the attempt ends; the contract's mode decides what follows ([D72](0072-contracts-probes-and-drift.md)). At run start, a declared contract no longer matches where the types alone show a conversion impossible, such as a struct to a number; a value that cannot be converted is found while reading.
- **Exhaustion.** Where `open` reaches an item whose smallest part does not fit its budget, it raises `ResourceExhausted` with a minimum that covers the call's remaining items where they state their sizes. A format that must be read whole stays within `open`'s memory budget.
- **Amends.** [D51](0051-adoption-of-existing-data.md): a partition key that only the path holds is read from the item's partition. [D62](0062-source-reads-and-publication.md) and [D72](0072-contracts-probes-and-drift.md): a declared mismatch at run start is a conversion the types show impossible; the check when opening is made on each batch, not by hash. [D63](0063-python-node-sdk.md): the runtime uses DuckDB's source class for Arrow streams where a release has it. [D65](0065-unit-specification-and-agent-unit-contract.md): an input's contract is checked batch by batch. [D70](0070-connectors-and-storage-kinds.md): `open` receives the columns to read and the most rows of a batch. [D74](0074-reading-and-writing-tabular-data.md): what `open` gives, the maximum of a batch, both engines naming their columns, declared conversions. [D85](0085-reading-and-writing-through-implementations.md): `open` gives batches, which the runtime delivers. [D86](0086-memory-and-cpu-of-a-unit.md): `open` refuses when it reaches the item that does not fit.

## Consequences

- A source or slice whose files differ is read in one call, without grouping files by contract or rewriting them.
- Narrow queries read only the columns they use, on both engines, and DuckDB plans from a stated row count.
- The memory DuckDB holds per stream stays near the target, whatever a row's width.
- An owner converts a column by declaring its type, and learns from the error which file holds a value that does not convert.
- A partition key column that a file lacks takes its partition's value.
- A declared mismatch can be found after rows were read; nothing is published either way.

## Rejected alternatives

- One call per contract, with files grouped by what they state. A source whose files differ would need a manifest per contract, and grouping by keys found does not settle for formats that state nothing.
- A stream from `open`. One schema for all batches cannot hold files that differ, and an error's class is lost on the way.
- Batches named by their item's key. Keys repeat across partitions ([D95](0095-storage-access-of-implementations.md)), so a batch could take another partition's key without an error.
- A tuple of item and batch. It can never carry another field.
- A hint of batch size. DuckDB holds several batches of every stream, and a hint bounds nothing.
- Columns only from Polars plans. DuckDB names its columns as Polars does, and reading every column took up to 43 times as long.
- Implicit conversions limited to widening where a type is declared. An owner who declares a column's type would have to write the conversion again in a workflow.
- Converting values that do not fit to nulls or setting them aside. Data would change or disappear without an error.
- Filling a partition key column the file lacks with nulls. Queries on the key give other rows without an error.
- A contract returned by `open`. The runtime checks each batch, whose schema says more.

## Follow-ups

- Predicates and row limits passed to `open`, with predicates for DuckDB plans ([D74](0074-reading-and-writing-tabular-data.md)).
- What holding a run means when a declared mismatch is found after its plan was recorded ([D47](0047-control-plane-structure.md)).
- Which added or removed columns are a declared mismatch at run start.
- A partition key's type, and which value wins where a file's column and its path disagree.
- The values of the target in bytes and of the largest number of rows of a batch.
- A disk for `open`, with the first format whose library reads only paths or whose raw files weigh in memory.
