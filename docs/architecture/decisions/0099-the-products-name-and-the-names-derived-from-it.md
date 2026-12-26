# 99. The product's name and the names derived from it

Date: 2026-12-26
Applies to: platform

## Status

Accepted

Amends [60. Code layout and tooling](0060-code-layout-and-tooling.md)
Amends [63. Python node SDK](0063-python-node-sdk.md)
Amends [64. Agent protocol](0064-agent-protocol.md)
Amends [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)
Amends [67. Shared IR schema package](0067-shared-ir-schema-package.md)
Amends [68. Single reader of Python node code](0068-single-reader-of-python-node-code.md)
Amends [79. SDK modules](0079-sdk-modules.md)
Amends [80. Forms of node code](0080-forms-of-node-code.md)
Amends [84. Resource limits and exhaustion](0084-resource-limits-and-exhaustion.md)
Amends [94. Plugin classes and the values they exchange](0094-plugin-classes-and-the-values-they-exchange.md)

## Context

The product had no name. The organization and the repository were placeholders, and so were the names that [D60](0060-code-layout-and-tooling.md) derives from them: the CLI's command, the Python packages' names and the Go module path; [D64](0064-agent-protocol.md) and [D65](0065-unit-specification-and-agent-unit-contract.md) named the protocol's packages under the placeholder prefix `tobenamed`. [D68](0068-single-reader-of-python-node-code.md) placed the schema and the reader in a namespace, `ir`, so that neither takes a top-level name that a library brought by node code could also take, while `units`, `sdk`, `nodes`, `connectors` and `implementations` kept generic top-level names. The SDK's module path is part of the Python interface that node code follows; IR version 0 is not frozen, so its interface still changes without a new version ([D56](0056-ir-documents-and-identifiers.md), [D79](0079-sdk-modules.md)).

## Decision

The product is named Shadouf, and every name that follows from the product's or the organization's name uses `shadouf`.

- **Name.** Shadouf, a transliteration of the Arabic شادوف, the counterpoised lift that raises water from a river into channels. The organization and the repository are `shadouf/shadouf`.
- **Go module.** `github.com/shadouf/shadouf`, following the organization ([D60](0060-code-layout-and-tooling.md)).
- **Python packages.** Every Python package is a module of one namespace package, `shadouf`: `shadouf.sdk`, `shadouf.units`, `shadouf.nodes`, `shadouf.connectors`, `shadouf.implementations`, `shadouf.ir.schema` and `shadouf.ir.reader`, with the distribution names `shadouf-sdk`, `shadouf-units`, `shadouf-nodes`, `shadouf-connectors`, `shadouf-implementations`, `shadouf-ir-schema` and `shadouf-ir-reader`. No package has an `__init__.py` in `shadouf/` or `shadouf/ir/`. Each lives under `src/shadouf/` in the folder [D60](0060-code-layout-and-tooling.md) gives it, and the linter counts `shadouf` as first-party.
- **Node code.** Node code imports the SDK's interface from `shadouf.sdk.nodes`, the only path readers recognize ([D79](0079-sdk-modules.md)).
- **CLI.** The CLI's command is `shadouf`.
- **Protobuf.** The protocol's packages take the prefix `shadouf`: `shadouf.agent.v1alpha1`, `shadouf.unit.v1alpha1` and `shadouf.agentunit.v1alpha1`, under `proto/shadouf/`, with Go code generated under `internal/gen/shadouf/` and Python code under `units/src/shadouf/units/_gen/`.
- **Documentation.** Module names are written in full, such as `shadouf.sdk.testing`. The documentation calls the product "the platform" in prose; the name appears in titles and identifiers.
- **Amends.** [D60](0060-code-layout-and-tooling.md): the module path, the Python packages and the path of their generated code, and the CLI's command. [D63](0063-python-node-sdk.md) and [D67](0067-shared-ir-schema-package.md): the packages' names. [D64](0064-agent-protocol.md) and [D65](0065-unit-specification-and-agent-unit-contract.md): the protocol's packages and the path of generated Python code. [D68](0068-single-reader-of-python-node-code.md): the schema and the reader are `shadouf.ir.schema` and `shadouf.ir.reader`. [D79](0079-sdk-modules.md), [D80](0080-forms-of-node-code.md), [D84](0084-resource-limits-and-exhaustion.md) and [D94](0094-plugin-classes-and-the-values-they-exchange.md): module names in full.

## Consequences

- Node code written against `sdk.nodes` is rewritten to import from `shadouf.sdk.nodes`, and the reader and the conformance corpus change with it.
- Where packages are installed in locations of their own, as in the development workspace, an `__init__.py` in `shadouf/` or `shadouf/ir/` makes `shadouf` a regular package there and hides the namespace's other packages; imports across packages then fail, and the tests show it.
- The coverage report keeps including namespace packages; without that, a package no test imports would leave the report and the gate would pass ([D90](0090-test-coverage.md)).

## Rejected alternatives

- "Shadoof", the commoner spelling in English. Its bare name is already taken on PyPI, as a GitHub account and as an npm scope.
- Prefixed top-level packages, such as `shadouf_sdk`. Seven top-level names where a namespace takes one.
- Renaming only the placeholders `units` and `sdk`. The generic top-level names would stay, against the reason of [D68](0068-single-reader-of-python-node-code.md).
- A module path, or a reverse-domain protobuf prefix, on a domain of the platform's own. Either needs the domain, and the module path a page that names the repository for as long as the module is imported; the prefix lengthens every call path.
- Keeping `tobenamed` until a stable version. Package names travel in calls, so a rename after a stable release would break the wire contract ([D64](0064-agent-protocol.md)).
- Writing module names without the `shadouf.` prefix by convention. The IR specification needs the full names, which node code imports, and the record would hold two forms of each.

## Follow-ups

- What the distribution `shadouf` installs, with publishing; whatever it installs, it ships no `shadouf/__init__.py`.
- A professional trademark clearance before the first public release, with the license ([D5](0005-distribution-and-tenancy.md)).
