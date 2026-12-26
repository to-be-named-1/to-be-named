# 72. Contracts, probes and drift

Date: 2026-11-28
Applies to: platform.webApp, platform.controlPlane, platform.database, platform.unitRuntime, platform.maintenanceUnit.probe

## Status

Accepted

Amends [4. Datasets as first-class objects](0004-datasets-as-first-class-objects.md)
Amends [11. Execution modes](0011-execution-modes.md)
Amends [41. IR text form, round-trip and structure](0041-ir-text-form-round-trip-and-structure.md)
Amends [42. Catalog persistence](0042-catalog-persistence.md)
Amends [49. Source probes](0049-source-probes.md)
Amends [62. Source reads and publication](0062-source-reads-and-publication.md)
Amends [64. Agent protocol](0064-agent-protocol.md)
Amends [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)
Amended by [78. Contract origin of node outputs](0078-contract-origin-of-node-outputs.md)
Amended by [96. Describing data and observing contracts](0096-describing-data-and-observing-contracts.md)
Amended by [97. Reading through open](0097-reading-through-open.md)

## Context

[D42](0042-catalog-persistence.md), [D49](0049-source-probes.md), [D62](0062-source-reads-and-publication.md), [D64](0064-agent-protocol.md) and [D65](0065-unit-specification-and-agent-unit-contract.md) speak of schemas, which describe tables; a dataset of another format type is described by what its type's contract schema allows ([D69](0069-format-types-and-their-implementations.md)), such as the reference genome and sort order of alignments. [D62](0062-source-reads-and-publication.md) records observed schemas, lets a declaration state one, and stops a run whose declared schema differs. Some formats describe themselves, while others, such as CSV or JSON documents, yield only a contract inferred from samples. [D42](0042-catalog-persistence.md) checks contract evolution at publication, yet a change that only affects an owner's own workflows breaks nothing of the platform's. A contract observed without anyone looking at it can mislead every plan built on it. An eager node's output is known only once it runs, so downstream plans cannot be derived before ([D41](0041-ir-text-form-round-trip-and-structure.md)).

## Decision

What describes a dataset in general, how contracts are identified, compared, observed and reviewed, and what happens when the data and a contract part.

- **Contracts.** A dataset is described by its contract, stated under its format type's contract schema; for tabular data, the contract is its schema. Wherever [D42](0042-catalog-persistence.md), [D49](0049-source-probes.md), [D62](0062-source-reads-and-publication.md), [D64](0064-agent-protocol.md) and [D65](0065-unit-specification-and-agent-unit-contract.md) speak of a dataset's schema, the contract is meant.
- **Canonical form and identity.** Each format type declares the canonical form of its contracts: what belongs to the contract and what is dropped before hashing, such as encodings of no meaning and writers' metadata. A contract is stored once and identified by the hash of its canonical form ([D42](0042-catalog-persistence.md)).
- **Change classification without enforcement.** A format type classifies changes to its contracts declaratively, by kind: additions, widenings, loosenings and reorderings, and removals, narrowings, tightenings and changes to fields that must not change. An addition can be bridged by reading older data under the newer contract only where the format type says so, as for nullable columns of tables. The classification serves mechanics only: reading together partitions written under different contracts, storage targets and the projection whose own rules refuse some changes ([D44](0044-minimum-technology-stack.md), [D55](0055-commits-to-table-format-storage-targets.md)), and showing a change's effect on downstream nodes and consumers before deploying. The platform enforces no compatibility rule and no policy of its own; an owner who wants protection declares a contract, which the runtime enforces on every batch it reads or writes, and full looks on files no implementation wrote ([D69](0069-format-types-and-their-implementations.md), [D96](0096-describing-data-and-observing-contracts.md)).
- **Probes.** A probe receives the connector, the bound location and connection, the path template and ignore list, the implementation with its settings and role overrides, the type's contract schema, and the recorded and declared contracts, in its unit's execution part ([D65](0065-unit-specification-and-agent-unit-contract.md)). It returns the position with how firmly it pins, the observed contract and the report of discovery ([D70](0070-connectors-and-storage-kinds.md)), with bytes from the listing and the format type's other size measures where a quick look obtains them without reading data ([D96](0096-describing-data-and-observing-contracts.md)); otherwise they are unknown ([D34](0034-capacity-and-size.md)).
- **Self-described and inferred.** An observed contract is marked as described by the data itself, such as a file's footer, a header or a database's catalog, or as inferred from samples, with what was sampled.
- **Observed and declared contracts.** When an observed contract changes, the new contract is recorded, plans reading it are built again ([D57](0057-node-type-contract.md)), and the change is classified and reported; runs proceed. A declared contract that the data no longer matches, where the types alone show that the data cannot be converted to it, is caught before anything is read, and the declaration chooses the reaction: holding the runs that read it, the default, until its owner reviews the change, accepting it through a change to the declaration that takes effect once deployed ([D41](0041-ir-text-form-round-trip-and-structure.md), [D45](0045-isolation-enforcement-and-role-model.md)), whereupon the held runs resume; or failing them at once, stating the difference. A value that cannot be converted is found when it is read: the attempt ends, and the mode decides what follows ([D97](0097-reading-through-open.md)).
- **Review at registration.** A source's first observed contract is presented to the person registering it, with the report of discovery and a preview: they accept it as observed, accept it and declare it, adjust it and declare it, or reject it and correct the declaration. Runs that read a source whose contract no one has confirmed wait for the confirmation. Registrations made by programs may accept the observed contract explicitly. Each environment's first probe is reviewed, and later environments are shown their differences from the contract already confirmed.
- **Review when publishing a new dataset.** Binding a node's output to a new dataset offers the same review: of the derived contract for a plan node, and for an eager node of the contract observed by a sample run ([D50](0050-development-mode.md)), a contract written by hand, or none. Publishing never waits for a review; an unreviewed contract is observed.
- **Contracts of eager outputs.** An eager node whose output contract is not declared is planned with the contract last observed for it: exact when the node is served from cache, and otherwise expected, checked when the node runs, with downstream plans derived again where it differs. A sample run or a declaration replaces it whenever its author wants certainty.
- **The check when opening.** When the runtime reads a delivered input, it checks each batch against the contract it expected after converting it ([D97](0097-reading-through-open.md)); for data an engine reads in place, it compares the schema the engine resolves with that contract ([D74](0074-reading-and-writing-tabular-data.md)). A difference is handled as the contract's mode states. The types it finds come from the contract the platform's files carry and from the stored types through the implementation's storage mapping ([D96](0096-describing-data-and-observing-contracts.md)) and, for data an engine reads itself, through that engine's known reading of those types, so that data the platform wrote never differs from its own contract ([D69](0069-format-types-and-their-implementations.md)).
- **Amends.** [D4](0004-datasets-as-first-class-objects.md): an uploaded dataset's contract starts as observed. [D11](0011-execution-modes.md): the datasets that a local backend's runs may not publish to are those with a declared contract. [D41](0041-ir-text-form-round-trip-and-structure.md): a port type may carry a contract under its format type's contract schema; the downstream contract of an output whose origin is observed is pending only until a run observes it, and contracts are checked as their mode states. [D42](0042-catalog-persistence.md): contracts are stored once by the hash of their canonical form, and contract evolution is classified and recorded at publication and enforced only through a declared contract. [D49](0049-source-probes.md): probes return observed contracts and reports of discovery. [D62](0062-source-reads-and-publication.md): observed contracts are reviewed at registration, and a declared contract holds or stops the runs that read it, as its declaration states. [D64](0064-agent-protocol.md): commit requests carry each output's contract. [D65](0065-unit-specification-and-agent-unit-contract.md): each input carries its contract's hash.

## Consequences

- An owner changes a dataset's contract as their workflows require; the platform reports the effects and carries out what its own mechanics need.
- A contract that plans are built on has been seen by a person, unless a program accepted it explicitly.
- Authors see schemas downstream of eager nodes from the last run, marked as expected, instead of pending.
- Contracts of every format type are compared, stored and checked alike.

## Rejected alternatives

- Compatibility rules enforced by the platform at publication. Whether a change is acceptable is a judgment about the owner's own data, which the platform cannot make.
- Policies of compatibility that owners set and the platform enforces. A declared contract already gives owners the protection they choose, without a second mechanism.
- A reviewed mode beside the observed and declared ones. It would differ from a declared contract that holds runs only in where the confirmed contract is kept, and a confirmed contract belongs in the declaration.
- Holding publication until its contract is reviewed. The producing node is the authority over its output, and an owner who wants the contract fixed declares it.
- Downstream contracts pending until a sample run, even after the workflow has run.

## Follow-ups

- The encoding of canonical contracts and the hash that identifies them, with the format of derivation results, which shares them.
- The syntax of contract modes and of declared contracts, with the dataset declarations (design agenda).
