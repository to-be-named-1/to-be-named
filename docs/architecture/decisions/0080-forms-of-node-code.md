# 80. Forms of node code

Date: 2026-12-07
Applies to: platform.controlPlane, platform.unitRuntime, platform.derivationUnit

## Status

Accepted

Amends [63. Python node SDK](0063-python-node-sdk.md)
Amends [66. Python node interface](0066-python-node-interface.md)
Amends [69. Format types and their implementations](0069-format-types-and-their-implementations.md)
Amends [77. SDK dependencies](0077-sdk-dependencies.md)
Amended by [99. The product's name and the names derived from it](0099-the-products-name-and-the-names-derived-from-it.md)

## Context

[D69](0069-format-types-and-their-implementations.md) lets a format type declare, for each language, the forms in which node code receives and returns its data: item forms, which give an item's files, and decoded forms, which convert through a hub. [D63](0063-python-node-sdk.md) and [D66](0066-python-node-interface.md) let eager code choose for each input an Arrow table, a Polars data frame or a pandas data frame, into which the runtime converts, and the contract that the reader reads from code carries the class of every port. A node could then hold its data in a plan, a table class, a decoded form or an item form, with nothing to say which it receives. [D74](0074-reading-and-writing-tabular-data.md) delivers data as any object that exports an Arrow C stream, read once, and rejected delivered data typed as pyarrow's classes. An Arrow table holds its data whole in memory, while a stream can be read as it is produced. Measured with pyarrow 26.0.1, Polars 2.2.0, pandas 3.1.2 and DuckDB 2.0.1: pyarrow ships no type information, so a type checker cannot check its classes; a protocol of the stream's export method matches the frames and results of Polars, pandas and DuckDB, and not a Polars lazy frame; a record-batch reader read a second time gives no rows in pyarrow, Polars and pandas without an error; DuckDB exports a stream three or four times for one read; and a pandas frame's stream carries pandas metadata, an index other than a range becoming a column.

## Decision

What node code receives and returns, for each kind of code, and how the SDK and readers name it.

- **Logical shape, never storage.** What node code holds follows from the kind of code and the format type of its port:
  - plans keep their inputs, an Ibis table or a Polars lazy frame over inputs that hold no data ([D57](0057-node-type-contract.md));
  - eager code receives and returns a type's data in its hub's form: for the hub `arrow`, any object that exports an Arrow C stream;
  - item forms serve only code that needs files: command nodes over any format type, and all code over a type without a hub.

  A format type states its hub and its item forms; which class serves each hub and each kind of plan is the platform's vocabulary.
- **One pass.** Whoever receives a stream reads its data at most once. The runtime's input allows the repeated exports that one read makes, and fails with its own message when a second read starts pulling data. Code that needs several passes holds the data itself, where its memory class states the cost ([D82](0082-stated-memory-classes.md)). The runtime reads each stream that eager code returns once, in no stated order and possibly at the same time as the others. Streams are taken as their producers export them: a pandas frame's index other than a range arrives as a column of the author's data.
- **The SDK's name.** `ArrowStream` is a protocol of the stream's export method, defined in `shadouf.sdk.formats` beside the hubs and exported by `shadouf.sdk.nodes` ([D79](0079-sdk-modules.md), [D99](0099-the-products-name-and-the-names-derived-from-it.md)); readers recognize it only as `shadouf.sdk.nodes.ArrowStream`. They recognize `pyarrow.Table`, `polars.DataFrame` and `pandas.DataFrame` only to reject them on a port, naming `ArrowStream`. The SDK's testing module gives eager code the same one-pass input, so that a test catches a second read.
- **Contracts.** The contract that a reader reads from code holds no class of a port's data: it follows from the node's plan and from the hub of the port's format type ([D58](0058-behavior-follows-properties.md)).
- **Amends.** [D63](0063-python-node-sdk.md) and [D66](0066-python-node-interface.md): eager code takes and returns `ArrowStream` for every input and output, and the runtime converts into no library's classes. [D69](0069-format-types-and-their-implementations.md): a type with a hub gives eager code its data in the hub's form, and item forms serve code that needs files. [D77](0077-sdk-dependencies.md): no node code asks for its input as a pandas data frame.

## Consequences

- Eager code can stream, so its memory class can be `fixed`, and the runtime never holds an input whole for it.
- A type checker checks eager code's annotations, and node code depends on no library's classes to receive data; it converts with any library that reads an Arrow C stream.
- A second read fails at once instead of returning no rows.
- Eager code returns any library's frame or result, since each exports the stream.

## Rejected alternatives

- An Arrow table as eager code's form. It holds the data whole in memory, so eager code could never stream, and pyarrow's classes carry no type information.
- A record-batch reader, or an iterator of record batches. A second read silently gives no rows, and node code would depend on pyarrow's classes ([D74](0074-reading-and-writing-tabular-data.md)).
- An input that the runtime keeps re-readable. The runtime would keep every input re-readable without knowing whether the code reads it twice.
- A class chosen for each input among Arrow, Polars and pandas. One node would hold its data in several forms with nothing to say which, and the runtime would convert into each library's classes.
- Dropping pandas index columns in the runtime. The runtime would interpret one library's metadata.
- Reading eager code's outputs in the order of their fields. It allows outputs that depend on each other, but forbids feeding several outputs into segments that run at the same time ([D83](0083-streamed-boundaries.md)).
- A port's class kept in contracts with fewer values. It would restate the plan and the hub, and could contradict them.
- Recognizing the protocol from `shadouf.sdk.formats` as well. Node code would have two names for one thing.

## Follow-ups

- A marker for the ports of format types other than tables whose hub is `arrow`.
- The forms of each format type in each language, for the compile-time check of a port's form ([D69](0069-format-types-and-their-implementations.md)), once types other than tables offer forms.
