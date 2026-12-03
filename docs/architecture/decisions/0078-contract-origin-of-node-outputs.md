# 78. Contract origin of node outputs

Date: 2026-12-03
Applies to: platform.webApp, platform.controlPlane, platform.unitRuntime, platform.derivationUnit

## Status

Accepted

Amends [41. IR text form, round-trip and structure](0041-ir-text-form-round-trip-and-structure.md)
Amends [46. Control-flow constructs](0046-control-flow-constructs.md)
Amends [47. Control-plane structure](0047-control-plane-structure.md)
Amends [57. Node-type contract](0057-node-type-contract.md)
Amends [58. Behavior follows properties](0058-behavior-follows-properties.md)
Amends [59. Column lineage](0059-column-lineage.md)
Amends [66. Python node interface](0066-python-node-interface.md)
Amends [72. Contracts, probes and drift](0072-contracts-probes-and-drift.md)

## Context

[D41](0041-ir-text-form-round-trip-and-structure.md) and [D57](0057-node-type-contract.md) gave each output port of a node type a mode, static, derived or dynamic, which node-type documents declared under the key `schema`, and [D72](0072-contracts-probes-and-drift.md) left renaming it to a contract mode as a follow-up. Whether an output's contract is known before the run already follows: a plan derives it, or a contract is stated for it ([D58](0058-behavior-follows-properties.md)), and a node is a plan where its `plan` field or its language says so. A declared mode can only agree with these properties or contradict them, as a plan node that declared an output depending on the data would. The record already names by "contract mode" the mode in a dataset's declaration, by which its contract is observed or declared, and a declared contract holds or fails the runs that read data no longer matching it ([D49](0049-source-probes.md), [D62](0062-source-reads-and-publication.md), [D72](0072-contracts-probes-and-drift.md)). Plans are built over tables only ([D66](0066-python-node-interface.md)), so the outputs of nodes over other format types are never derived. [D72](0072-contracts-probes-and-drift.md) made the contract what describes a dataset, a table's contract being its schema, while the record of node types and derivation still speaks of schemas.

## Decision

How the contract of a node's output becomes known, and what node types and derivation call it.

- **Contract origin.** The contract of each output has an origin: **derived** for the outputs of plan nodes, from their plan; **stated** where a contract is stated for the output before the run ([D41](0041-ir-text-form-round-trip-and-structure.md), [D72](0072-contracts-probes-and-drift.md)); and **observed** otherwise, known once the node runs. Readers and the compiler determine the origin from these properties; no document declares it, and the output ports of a node-type document hold no mode.
- **Contracts, not schemas.** The record of node types and derivation speaks of the contracts of a node's inputs and outputs and of the contracts derivation returns ([D72](0072-contracts-probes-and-drift.md)). Schema remains the name of a table's contract where the text concerns tables alone, such as column selectors expanded against an input's schema and column lineage.
- **Amends.** [D41](0041-ir-text-form-round-trip-and-structure.md): an output's contract origin follows from the node's properties, and is stated, derived or observed. [D46](0046-control-flow-constructs.md), [D47](0047-control-plane-structure.md), [D57](0057-node-type-contract.md) and [D58](0058-behavior-follows-properties.md): node types and derivation speak of contracts. [D59](0059-column-lineage.md): a run checks the columns of an output whose contract is observed. [D66](0066-python-node-interface.md): its follow-up on what eager nodes state about their outputs speaks of contracts. [D72](0072-contracts-probes-and-drift.md): the output-schema mode is removed rather than renamed.

## Consequences

- A node-type document cannot state an origin that contradicts its plan, and generated documents hold no field that the code already determines.
- A way for nodes over other format types to derive or state the contracts of their outputs adds a property from which the origin follows, and changes no document already written.
- "Contract mode" names only the contract mode of a dataset's declaration.

## Rejected alternatives

- Renaming the key to a contract mode. The record names by that phrase the contract mode of a dataset's declaration, whose values differ.
- Keeping a declared key under another name, such as `contract_origin`. It would restate the node's `plan` and the contracts stated for its outputs, and could contradict them.
- The key `contract`, which names the contract a port type may carry ([D41](0041-ir-text-form-round-trip-and-structure.md)), or `mode`, beside a node type's execution `modes`.
- The names static and dynamic for the origins. They say when a contract is known rather than where it comes from, and observed is the record's word for a contract taken from data ([D72](0072-contracts-probes-and-drift.md)).

## Follow-ups

- Where and how the contract of an output is stated, by its node type, its code or a declaration, and whether a stated contract is exact or expected, as the expected columns of [D41](0041-ir-text-form-round-trip-and-structure.md) are, with the contract a port type may carry.
