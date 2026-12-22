# 88. Testing node types

Date: 2026-12-21
Applies to: platform

## Status

Accepted

Amends [79. SDK modules](0079-sdk-modules.md)
Amends [83. Streamed boundaries](0083-streamed-boundaries.md)

## Context

[D79](0079-sdk-modules.md) gives the SDK's testing module what the tests of node types and plugins use in place of the platform. [D83](0083-streamed-boundaries.md) keeps no row order across boundaries, so a node whose result depends on order declares its sort key, and left a warning from derivation for operators known to depend on order as a follow-up. [D82](0082-stated-memory-classes.md) has each node type state its memory class as tested. The spike of [D27](0027-ibis-for-relational-node-definitions.md) and its review (#115) found that engines keep no public list of the operators whose results depend on order: DuckDB's flag for them is internal and its documented list leaves out approximate quantiles, and Polars' plan forms are deprecated or unstable. A detector over compiled SQL missed every case of ties.

Running a node over shuffles of one input finds dependence on order whatever its cause, since any input is valid and a difference between those runs proves it. Over 185 variants of the spike's nodes, data generated from their input schemas, each column drawn from a small set of values for its type shared by the columns of that type, caught 25 of the 34 variants that depend on order at 12 rows and 28 at 100 and 1,000 rows, and flagged among the other variants only ones that vary once ties exist. Values drawn from wide ranges caught 3 at 12 rows and left joins empty; adding the literals of the compiled plan caught fewer at 12 rows and overflowed hashed keys. A schema alone cannot give a string's format or a number's safe range.

## Decision

What the SDK's testing module provides for testing node types, what it checks, and who must pass it.

- **The testing environment.** The SDK's testing module provides the environment in which node types are tested: datasets generated from a node type's input contracts with their edge cases, the checks it runs, and room for authors' own datasets and hints. A generated dataset draws each column from a small set of values for its type, shared by the columns of that type so that keys join, with about one value in eight null, from a seed. The generator takes hints for each column, such as formats, ranges and sets of values, and authors may add datasets of their own.
- **The order check.** The module runs a node type four times at one thread, over a dataset as generated, shuffled twice and reversed, at 12 and at 1,000 rows, compares the results as multisets, holding floats equal within a tolerance, and reports a difference as dependence on row order, naming the rows that differ. It runs node code, so it serves plans, eager code and command nodes alike, and it keeps no list of operators.
- **Empty outputs.** The module reports, as a note, a node type that returns no rows on every generated dataset.
- **Who passes.** The platform's node types pass the module's checks, or state why not, before they are published. For other authors the module is a test they run, never a condition of publication.
- **Other format types.** Shuffling applies where a format type's items carry no order; generating data is a capability of each format type, designed with it.
- **Amends.** [D79](0079-sdk-modules.md): the SDK's testing module provides the testing environment of node types and plugins. [D83](0083-streamed-boundaries.md): dependence on an undeclared order is found by verification and by the testing module, and its follow-up on a warning from derivation is answered by the order check.

## Consequences

- Dependence on order, ties and approximate aggregates are found before a node type is published, whatever its engine or kind of code.
- An author's tests need no fixtures for the checks the module provides.
- A node type that rightly returns no rows on generated data, as a check that reports violations may, is noted, never refused.
- Code nodes are never run by the platform's tests, so verification finds their dependence on order only in runs ([D7](0007-reproducibility-guarantee.md)).

## Rejected alternatives

- A warning from derivation, from lists of the operators of each engine that depend on order. Engines keep no public list, and a detector over compiled SQL missed every case of ties.
- Test data supplied by authors only. Ties and edge cases would depend on what each author remembers.
- Refusing operators that depend on order and state none. They break nothing of the platform's.
- Generated values from wide ranges, or with the plan's literals added. Ties rarely form, joins come out empty, and literals overflowed hashed keys.
- A reader rule refusing a default on a sort-key parameter, or a sort key of a single column. It refuses declarations that break nothing.

## Follow-ups

- Opt-in strictness, which would check node code the platform's tests never run, such as code nodes and other authors' node types: a project setting requiring installed plugins' node types to carry passing results of the testing module, or the order check run in derivation over generated data.
- Where the hints for each column are declared.
- Generators for format types other than tables.
