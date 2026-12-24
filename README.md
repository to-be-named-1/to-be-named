# to-be-named

A workflow orchestration platform for data engineering, data science and machine learning. The product is not
named yet; the repository and organization names are placeholders.

The architecture is recorded in [`docs/architecture/`](docs/architecture/workspace.dsl) and the IR specification in
[`docs/ir/`](docs/ir/README.md); [`docs/README.md`](docs/README.md) describes both and their conventions, and the decisions behind the code
layout and tooling are recorded there.

## Layout

| Folder | Holds | Language |
|---|---|---|
| `controlplane/` | Control-plane server: one package tree per bounded context under `internal/` | Go |
| `agent/` | Data-plane agent | Go |
| `cli/` | Command-line interface | Go |
| `internal/` | Go code shared between containers | Go |
| `proto/` | Protobuf contracts | Protobuf |
| `ir/` | IR schema, reader of Python node code, and their conformance corpus | JSON Schema, Go, Python |
| `units/` | Unit runtime and the units it runs | Python |
| `sdk/` | Python SDK | Python |
| `nodes/` | Node types the platform publishes | Python |
| `connectors/` | Connectors to storage kinds, for managed and external data, that the platform publishes | Python |
| `implementations/` | Format implementations the platform publishes | Python |
| `webapp/` | Web application | TypeScript |
| `tools/` | Scripts behind the documentation, IR and CI checks | Python, Go, shell |
| `docs/` | Architecture record and IR specification | Markdown, Structurizr DSL |

## Development

Prerequisites: Git, Docker, [Go](https://go.dev/dl/) (any recent version; `go.mod` fetches the exact toolchain),
[uv](https://docs.astral.sh/uv/) (it installs Python 3.14 itself), [Node 26](https://nodejs.org/) (`webapp/.nvmrc`) with
[pnpm](https://pnpm.io/installation) (any recent version; it switches to the one `webapp/package.json` fixes),
Python 3 for the documentation scripts, and GNU Make.

| Command | Runs |
|---|---|
| `make go-check` | `go test`, a check that tests cover every statement, and golangci-lint, which includes `go vet` |
| `make py-check` | `uv sync --locked`, ruff, pyright and pytest under coverage.py, which fails below full coverage |
| `make web-check` | `pnpm install --frozen-lockfile`, Biome, `tsc`, Vitest with full coverage and the Vite build |
| `make docs-check` | Structurizr validation and the documentation checks |
| `make ir-check` | The IR schema and its conformance corpus |
| `make ir-corpus` | Writes the expected files of the corpus's Python cases; a helper for authors, not a check |
| `make proto-gen` | Generates Go code from `proto/` into `internal/gen` |
| `make proto-check` | `buf lint`, `buf breaking` against `dev` and a check that `internal/gen` is current |
| `make check` | Every check above |
| `make help` | Every target |

Pinned image tags live in `docker-compose.yml`; tool versions otherwise come from `go.mod`, `uv.lock`,
`webapp/pnpm-lock.yaml`, `webapp/.nvmrc` and `.python-version`, except buf's, which `tools/proto/buf.sh` pins.
CI runs the same targets, one workflow per stack, on changes to that stack's files.
