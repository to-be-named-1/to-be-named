# 60. Code layout and tooling

Date: 2026-10-26
Applies to: platform

## Status

Accepted

Amended by [63. Python node SDK](0063-python-node-sdk.md)
Amended by [64. Agent protocol](0064-agent-protocol.md)
Amended by [65. Unit specification and agent–unit contract](0065-unit-specification-and-agent-unit-contract.md)
Amended by [67. Shared IR schema package](0067-shared-ir-schema-package.md)
Amended by [68. Single reader of Python node code](0068-single-reader-of-python-node-code.md)
Amended by [69. Format types and their implementations](0069-format-types-and-their-implementations.md)
Amended by [79. SDK modules](0079-sdk-modules.md)
Amended by [90. Test coverage](0090-test-coverage.md)
Amended by [99. The product's name and the names derived from it](0099-the-products-name-and-the-names-derived-from-it.md)

## Context

[D44](0044-minimum-technology-stack.md) chose the languages: Go for the control plane and the agent, Python for the unit runtime, React and TypeScript for the web application. [D47](0047-control-plane-structure.md) and [D54](0054-domain-driven-design.md) give each bounded context its own package tree. Frontend, backend and data work proceed in parallel, meeting at contracts that both sides change together: the IR schema, the protobuf contracts of [D40](0040-protocol-between-the-control-and-data-planes.md) and [D44](0044-minimum-technology-stack.md), node-type documents and the format of derivation ([D57](0057-node-type-contract.md)). Every contributor's first commit depends on where code lives and which tool versions check it.

## Decision

One repository holds every container's code, the contracts and the documentation, laid out by container, with each tool's version pinned in one place.

- **Repository.** One repository, so that a contract and both of its sides change in one commit.
- **Folders.** One per container with code: `controlplane/`, `agent/` and `cli/` in Go, each with `cmd/` and `internal/`; `units/`, `sdk/`, `nodes/`, `connectors/` and `implementations/` in Python; `webapp/` in TypeScript. Code generated from `proto/` is committed, under `internal/gen/` for Go and `units/src/shadouf/units/_gen/` for Python, and a protobuf check generates it again ([D64](0064-agent-protocol.md), [D65](0065-unit-specification-and-agent-unit-contract.md), [D99](0099-the-products-name-and-the-names-derived-from-it.md)). Go code shared between containers lives in `internal/` at the root, protobuf contracts in `proto/`, the IR schema, the reader of Python node code and their conformance corpus in `ir/`, under `ir/schema/` and `ir/reader/` ([D67](0067-shared-ir-schema-package.md), [D68](0068-single-reader-of-python-node-code.md)), the checks' scripts in `tools/` and the documentation in `docs/`.
- **Go.** One module at the root, `github.com/shadouf/shadouf` ([D99](0099-the-products-name-and-the-names-derived-from-it.md)); Go's rule on `internal` packages keeps containers from importing one another's internals. The control plane's packages form one tree per bounded context under `controlplane/internal/<context>/` ([D47](0047-control-plane-structure.md), [D54](0054-domain-driven-design.md)). Go 1.27, with the toolchain fixed exactly in `go.mod`. Tests use the standard library and go-cmp, and `go test` measures their coverage ([D90](0090-test-coverage.md)); golangci-lint v2 runs its standard linters with errorlint and misspell in the US locale, and gofmt and goimports as formatters.
- **Python.** CPython 3.14, one version per base image ([D44](0044-minimum-technology-stack.md)). A uv workspace at the root with seven members, `units`, `sdk`, `nodes`, `connectors`, `implementations`, `ir/schema` and `ir/reader`, and one lockfile; each member's package is a module of the namespace `shadouf` ([D99](0099-the-products-name-and-the-names-derived-from-it.md)). `shadouf.sdk` holds the interfaces node code follows and the derivation and execution that call it, in a module for each concern ([D63](0063-python-node-sdk.md), [D79](0079-sdk-modules.md)); the other four depend on it and never import one another. Each kind of unit is an entry point of `shadouf.units`; `shadouf.nodes`, `shadouf.connectors` and `shadouf.implementations` hold the node types, connectors and format implementations the platform publishes ([D69](0069-format-types-and-their-implementations.md)). ruff lints and formats, pyright checks types, pytest runs the tests and coverage.py measures their coverage ([D90](0090-test-coverage.md)).
- **TypeScript.** Node 26, the long-term support release; pnpm, its version fixed in `package.json`; React 19, Vite 8 and TypeScript 7; Vitest for tests and their coverage ([D90](0090-test-coverage.md)); Biome for lint and format.
- **Pinned versions.** A tool's version is fixed by its own lockfile or toolchain line where it has one (`go.mod`, `uv.lock`, the pnpm lockfile), and otherwise by an exact image tag in `docker-compose.yml`: golangci-lint, Structurizr and jv. Images pin exact versions of the libraries they ship ([D63](0063-python-node-sdk.md)). `make go-check`, `make py-check` and `make check` run the same checks locally and in CI, where every stack's workflow starts on every pull request and skips its checks when none of its paths changed.
- **Names.** The control plane's and the agent's binaries are `controlplane` and `agent`. The CLI's command, `shadouf`, and the Python packages' names follow the product's name, and the module path follows the organization's ([D99](0099-the-products-name-and-the-names-derived-from-it.md)).

## Consequences

- Renaming the organization changes the module path and every Go import, in one search and replace.
- Each stream can begin with the conventions in place, against fakes of the contracts it does not own.
- The check that the control plane's package trees match its component groups can cite this layout.

## Rejected alternatives

- A repository per stream or per container. A contract and both of its sides could not change in one commit, and the IR corpus and protobuf files would be copied between repositories.
- A Go module per container, joined by a workspace. Nothing is released as a separate library, and separate modules would version the shared contracts apart.
- An assertion library for Go tests. The standard library with go-cmp's diffs covers the same needs without a further dependency.
- mypy. pyright checks the same annotations and is faster in editors.
- npm. pnpm resolves dependencies strictly and installs faster.
- ESLint with Prettier. Two tools and two configurations, where Biome is one.
- Installing golangci-lint with `go install` or as a Go tool dependency. Its maintainers support only the released binaries and image, since a local build depends on the local Go version and can alter the project's dependencies.

## Follow-ups

- Building the units' images, with the image builder and registry (technology table).
