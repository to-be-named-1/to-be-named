# 79. SDK modules

Date: 2026-12-07
Applies to: platform, platform.controlPlane, platform.unitRuntime, platform.derivationUnit, platform.maintenanceUnit.probe

## Status

Accepted

Amends [60. Code layout and tooling](0060-code-layout-and-tooling.md)
Amends [69. Format types and their implementations](0069-format-types-and-their-implementations.md)
Amended by [88. Testing node types](0088-testing-node-types.md)
Amended by [94. Plugin classes and the values they exchange](0094-plugin-classes-and-the-values-they-exchange.md)
Amended by [99. The product's name and the names derived from it](0099-the-products-name-and-the-names-derived-from-it.md)

## Context

[D63](0063-python-node-sdk.md) places in the SDK the interface that node code follows, the capabilities of format implementations and connectors, and derivation and execution; [D69](0069-format-types-and-their-implementations.md) and [D70](0070-connectors-and-storage-kinds.md) add the descriptors of format types, a protocol for each capability, an error vocabulary, the loader's check of a class against its document and a testing module with a storage connector over a local folder. Node code, plugins and the runtime each use a different part: node types refer to format types, never to implementations, connectors or storage. Every name of the SDK, the node interface beside the reader's, is reached from its top-level package. The package that holds the platform's format implementations is named `families` ([D60](0060-code-layout-and-tooling.md)), although several implementations may serve one family and what it holds are implementations of format types.

## Decision

The modules of the SDK, the module from which readers recognize the node interface, and the name of the package of the platform's format implementations.

- **One module per concern.** The package `shadouf.sdk` holds only its docstring and exports nothing ([D99](0099-the-products-name-and-the-names-derived-from-it.md)). Each concern is a module of its own:
  - `shadouf.sdk.nodes`: what node code is written with, the node decorator, the markers, `Value` and the form of eager tabular data ([D80](0080-forms-of-node-code.md)), and what it asks of the runtime ([D84](0084-resource-limits-and-exhaustion.md));
  - `shadouf.sdk.reading`: the reading of node code into contracts ([D68](0068-single-reader-of-python-node-code.md));
  - `shadouf.sdk.formats`: the base of format-type descriptors and the platform's vocabularies of their parts, with a submodule for each format type the platform owns, such as `shadouf.sdk.formats.tabular` ([D69](0069-format-types-and-their-implementations.md));
  - `shadouf.sdk.budgets`: the budget of memory and threads that implementations receive and `budget()` extends ([D94](0094-plugin-classes-and-the-values-they-exchange.md));
  - `shadouf.sdk.storage`: locations, files and items, which implementations and connectors share ([D81](0081-file-revisions-and-read-checks.md));
  - `shadouf.sdk.implementations` and `shadouf.sdk.connectors`: the capability protocols of format implementations and of connectors, and what each receives and returns, among them the request object of each function ([D94](0094-plugin-classes-and-the-values-they-exchange.md));
  - `shadouf.sdk.engines`: the engines, the engine formats and their options, and each engine's integration with the runtime, including how it binds the secrets a plan reads ([D57](0057-node-type-contract.md));
  - `shadouf.sdk.errors`: the error vocabulary, each code mapped to a failure class;
  - `shadouf.sdk.loading`: the loader's check of a plugin class against its document;
  - `shadouf.sdk.testing`: the testing environment of node types and plugins: what their tests use in place of the platform, the datasets and checks it provides ([D88](0088-testing-node-types.md)), and the conformance suites.

  Public modules declare what they export, and helpers are private modules.
- **The node interface.** Readers recognize the node decorator, the markers and `Value` from `shadouf.sdk.nodes` only.
- **Implementations.** The package of the platform's format implementations is `shadouf.implementations`, with a subpackage for each format type, such as `shadouf.implementations.tabular.parquet`.
- **What the SDK does not hold.** The storage layer stays in the unit runtime ([D71](0071-storage-layout-and-file-checksums.md)) and the agent–unit client in the runtime ([D65](0065-unit-specification-and-agent-unit-contract.md)); the SDK defines only the interfaces they serve. The descriptor modules of third parties' format types ship in their bundles ([D69](0069-format-types-and-their-implementations.md)).
- **Amends.** [D60](0060-code-layout-and-tooling.md): the Python folder and workspace member `implementations` replaces `families`. [D69](0069-format-types-and-their-implementations.md): `implementations` holds the platform's format implementations.

## Consequences

- Node code imports from `shadouf.sdk.nodes`, plugins from the modules of their kind, and neither namespace holds the other's names.
- Node code written against the package `shadouf.sdk` itself is rewritten to import from `shadouf.sdk.nodes`; IR version 0 is not frozen.
- The linter's bans on importing the packages `shadouf.implementations` and `shadouf.connectors` name those packages in full, so they leave the SDK's modules `shadouf.sdk.implementations` and `shadouf.sdk.connectors` alone.

## Rejected alternatives

- Every name re-exported from the package `shadouf.sdk`. Node authors and plugin authors would share one namespace, and node code would see protocols that node types never refer to.
- Singular names, such as `shadouf.sdk.connector`, or a `shadouf.sdk.plugins` package. The record's terms are plural, and each module holds every capability of its kind.
- The `tabular@1` descriptor in the package of implementations. Node types refer to format types, and would then depend on the package of implementations.
