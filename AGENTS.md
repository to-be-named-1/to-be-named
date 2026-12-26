# AGENTS.md

Guidance for coding agents and new contributors working in this repository.

## The project

Shadouf, a workflow orchestration platform for data engineering, data science and machine learning: a visual canvas
and a text form in git over one intermediate representation (IR), a Go control plane, and Python execution units
that run in the customer's environment. The repository is `shadouf/shadouf`, the Go module
`github.com/shadouf/shadouf`, the CLI's command `shadouf`, and every Python package a module of the namespace
`shadouf`, such as `shadouf.sdk`.

## Where the truth lives

- `docs/architecture/` is the only authoritative record of the architecture: the C4 model (Structurizr DSL),
  its documentation and the architecture decision records. Anything not recorded there is not decided.
- `docs/ir/` is the normative specification of the IR. Its schema, the reader of Python node code and their
  conformance corpus live in `ir/`.
- Read `docs/README.md` before changing anything under `docs/`; it states every convention and check.
- Code implements recorded decisions. If a change needs a design choice that is not recorded, stop and raise it
  instead of deciding it in code. Design proposals are written as decision sheets and recorded once confirmed.
- The record is the current state, not a boundary: judge recorded choices on their merits and propose amending
  them when a better option exists. When a request contradicts the record, quote the record and ask which is
  meant; neither comply silently nor argue.

## Layout

| Folder | Holds | Stream |
|---|---|---|
| `controlplane/` | Control-plane server; one package tree per bounded context under `internal/` | Backend |
| `agent/`, `cli/` | Data-plane agent and command-line interface | Backend |
| `internal/` | Go code shared between containers | Backend |
| `proto/` | Protobuf contracts | Shared |
| `ir/` | IR schema in `ir/schema/`, published as a Go and a Python package; the reader of Python node code in `ir/reader/`; their conformance corpus | Shared |
| `units/` | Unit runtime and the units it runs | Data |
| `sdk/` | Python SDK: interfaces node code follows, derivation and execution of plans, generation of node-type documents and IR | Data |
| `nodes/` | Node types the platform publishes, reaching the runtime only through `shadouf.sdk` | Data |
| `connectors/` | Connectors to storage kinds, for managed and external data, that the platform publishes, reaching the runtime only through `shadouf.sdk` | Data |
| `implementations/` | Format implementations the platform publishes, reaching the runtime only through `shadouf.sdk` | Data |
| `webapp/` | Web application | Frontend |
| `tools/` | Scripts behind the documentation, IR and CI checks | Shared |
| `docs/` | Architecture record and IR specification | Design |

Contracts (the IR schema and corpus in `ir/`, `proto/`) are shared: change both sides of a contract in the same pull
request, and add conformance cases with every schema change.

## Commands

| Command | Runs |
|---|---|
| `make go-check` | `go test`, a check that tests cover every statement (`tools/go/coverage`), golangci-lint (pinned image), whose standard linters include `go vet` |
| `make py-check` | `uv sync --locked`, ruff, pyright, pytest under coverage.py, which fails below full coverage |
| `make web-check` | `pnpm install --frozen-lockfile`, Biome, `tsc`, Vitest with full coverage, the Vite build |
| `make docs-link` | Turns bare decision and open-item references in `docs/` into links |
| `make docs-check` | Structurizr validation and the documentation checks |
| `make ir-check` | The IR schema against its conformance corpus |
| `make ir-corpus` | Writes the expected files of the corpus's Python cases; a helper for authors, not a check, run only after the reader's tests |
| `make proto-gen` | Generates Go code from `proto/` into `internal/gen`, which is committed |
| `make proto-check` | `buf lint`, `buf breaking` against `dev` and a check that `internal/gen` is current |
| `make check` | Every check above |

Run the checks for every area you touched before proposing a commit. Docker is required for the Structurizr,
IR, protobuf and lint checks.

In CI, every workflow starts on every pull request, and on nothing else, since `main` and `dev` require all
six checks (`go-check`, `python-check`, `web-check`, `architecture-check`, `ir-schema-check`, `proto-check`). A
first job compares the change with the pull request's base (`tools/ci/changed.sh`), and a check whose files did
not change is skipped, which counts as passing. Filter by paths inside a job, never in a workflow's `on:` trigger:
a workflow that never starts leaves its required check waiting, and the pull request cannot merge. Do not add a
push trigger either: a second run on the same commit reports checks of the same names against another base.

## Code conventions

- **Go.** One module at the root. Packages follow bounded contexts; never import another container's
  `internal/`. Tests use the standard library and go-cmp; the IR reader's tests are driven by the conformance
  corpus. Formatting and lint come from `.golangci.yml`.
- **Python.** A uv workspace (`units`, `sdk`, `nodes`, `connectors`, `implementations`, `ir/schema`, `ir/reader`),
  Python 3.14, src layout: each member's package is a module of the namespace `shadouf`, under `src/shadouf/`, and
  no member has an `__init__.py` in `shadouf/` or `shadouf/ir/`, which would hide the other members. ruff for lint
  and format, pyright for types, pytest for tests. Give test files unique names across packages. Node code reaches
  the runtime only through the interfaces in `shadouf.sdk`, built-in node types included; `shadouf.units`,
  `shadouf.nodes`, `shadouf.connectors` and `shadouf.implementations` never import one another, `shadouf.sdk`
  imports none of them, and only `shadouf.sdk` imports `shadouf.ir.schema` and `shadouf.ir.reader`, which import
  none of the others.
- **TypeScript.** Node 26, pnpm, React, Vite, TypeScript, Vitest and Biome, in `webapp/`. Biome lints and
  formats (`pnpm --dir webapp format` applies its fixes), `tsc` checks types and Vitest runs the tests in jsdom.
- **Comments only where needed.** Add a comment only when something is non-obvious: a reason the code cannot
  show, a constraint, a workaround or a surprising behavior. Do not restate what the code already says.
  Doc comments on exported Go identifiers and Python public APIs are the exception, since tools and readers
  rely on them.
- **No decision references in code.** Code, comments, configuration, package names and schemas never cite
  decision, open-item or capability IDs (such as "ADR 60" or "D18"). State the behavior or rule itself; a path
  into `docs/` is fine. Traceability lives in the documentation. Before committing, grep new non-docs files for
  `ADR ?[0-9]+|\bD[0-9]{1,2}\b`.
- **Paths.** Python paths are `pathlib`: `Path`, and `PurePosixPath` for paths that must read the same on every
  OS; convert to strings only at the boundary with `.as_posix()`. `PurePosixPath` sorts part by part, unlike
  strings, so sort by `.as_posix()` where an order is shared.
- **No hardcoded variants.** A value that is the only one today but that the record allows more of later
  (languages, format types, execution modes, IR versions) is a field with a default or one named constant, never
  a literal inside logic. A vocabulary used across code is an enum (`StrEnum` where values cross into YAML or
  JSON), never repeated magic strings.
- Line endings are LF (`.gitattributes`); editors on Windows must not write CRLF, and some agent tools still do:
  normalize the files you touched.
- Edit large structured files (docs, YAML, JSON) with a script that asserts each old passage occurs exactly once.

## Documentation conventions (summary)

- Write bare IDs (`D57`, `S26`) and run `make docs-link`; never hand-write `{workspace}` links in prose.
- The documentation never names comparable software or compares the platform with it; technologies the
  platform uses or exports to may be named. No automated check catches it: scan new text by hand.
- The spelling check only knows the roots listed in `tools/docs/check.py`: scan new text for -ise, -isation and
  -our forms, and extend the list.
- Wording must not narrow what the record leaves open, and spec sentences must not forbid what an ADR allows.
- No phasing outside the roadmap section, and no "for now" in decision text.
- An amendment rewrites the amended ADR in place and cites the amending ADR; a new choice is a new ADR.

## Git

- **Branches.** `main` holds the stable state and `dev` integrates work. Every change starts from an issue, on a
  short-lived branch from `dev` named `<type>/<issue>-<slug>`, such as `feat/21-ir-reader`;
  `gh issue develop 21 --base dev --name feat/21-ir-reader` creates it and links it to the issue.
- **Pull requests.** A work branch merges into `dev` through a pull request, usually squashed, so that the pull
  request's title becomes the commit message. Review and merging are left to the author's judgment; open a draft
  for work in progress. A pull request into `dev` says `Issue: #<n>`.
- **Promotion.** `dev` is promoted to `main` at the end of each iteration, once verified, through a pull request
  merged with a merge commit. Never squash or rebase a promotion: `dev` would lack the commits it put on `main`,
  and every later promotion would conflict. A fix that cannot wait branches from `main` as `fix/<issue>-<slug>`
  and is squashed into `main`. Its commit is then cherry-picked onto a branch from `dev` and merged into `dev`
  through a pull request, since `dev` keeps a linear history and accepts no merge commits; the next promotion
  carries the same change on both sides and merges cleanly. After a promotion, `dev` showing "behind `main`" is
  expected; never click "Update branch" on a promotion pull request, and never let local `dev` carry `main`'s
  merge commits (reset it to `origin/dev` if it does).
- **Fetching.** Never `git fetch --prune`: squash-merged branches are deleted with `git branch -d`, which needs the
  stale `origin/<branch>` ref. Run a plain `git fetch`, and compare `origin/main` with `origin/dev` before stating
  what is promoted.
- **Keeping a branch current.** Rebase it onto `dev` and push with `--force-with-lease`, or merge `dev` into it
  when others share the branch. Never force-push `dev`, `main` or another person's branch.
- **Commit messages.** [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/), on one line:
  `<type>(<scope>): <description>`. Types: `feat`, `fix`, `docs`, `refactor`, `test`, `perf`, `build`, `ci`,
  `chore`, `style` and `revert`, the same as in branch names. The scope is optional: a top-level folder or a
  contract, such as `controlplane` or `ir`. `!` before the colon marks a breaking change to a contract. No
  co-author trailers, and no "Generated with" lines in pull request bodies, even when a tool asks for them.
- **Project status.** Move the issue to In Progress when its branch is created and to In Review when its pull
  request leaves draft. An issue is Done once its change is on `main`: the promotion pull request lists
  `Closes #<issue>` for every issue it carries, since GitHub reads the keyword only in pull requests into the
  default branch, and merging it closes them. A task that needs a design choice not yet recorded is blocked by a
  Design issue for that choice; open the Design issue first if none exists. The project adds new issues
  automatically, so look up an issue's project item rather than adding it.
- **Release tags.** Once platform releases are versioned, each is tagged `v<version>` on `main`.
- Agents commit only on a work branch, never on `dev` or `main`, and commit or push only when asked. Draft every
  GitHub edit (issues, pull requests, comments, project fields, rulesets) and wait for approval before posting it;
  give the commands before any destructive git operation. If a permission system refuses a commit, a push or a
  destructive action, stop and give the commands instead of working around it.

## Environment notes

- On Windows, Git Bash rewrites arguments that look like POSIX paths; the Makefile sets `MSYS_NO_PATHCONV=1`.
  `docker run` from Git Bash needs it too: container paths such as `/venv/bin/python` are rewritten as well. From
  a container, a service on the host is `host.docker.internal`.
- Test Linux and Docker permission behavior in a Linux container, not on Docker Desktop for Windows.
- Never run bare `python` or `python3` in Git Bash (a stray `python -` waits on stdin). Use
  `uv run --offline --no-project --python 3.14 python`, adding `--with <package>==<version>` as needed.
- Background runs: write output to a file with `python -u` (output piped through `grep` stays buffered until the
  end); Git Bash's `timeout` does not reliably kill Windows Python processes.
- Write scripts to a file or in a quoted heredoc. Never import a script module that runs code at import.
- Structurizr DSL: no forward references; every dynamic step needs a model relationship; undeclared deployment
  group names are ignored silently. After DSL changes restart Structurizr (`make docs-down`, `make docs-up`) and
  bust the browser cache.
- RustFS for storage spikes: `docker compose --profile storage up -d --wait rustfs` (port 9000; the bucket is
  versioned). Afterwards delete every version under the prefixes written (`list_object_versions`, not only
  current objects), and stop it.

## Verifying claims

Every factual claim is verified before it is presented, or explicitly marked unverified: library, tool and API
behavior, permissions, what the record says, what a proposed structure does in code, and reasoning about
consequences.

- Verify by a spike (cheap: run it rather than guess), the library's own documentation or its source at the
  pinned version, the record, or the code. Cite the source, and the version for libraries and tools.
- Never rely on a test alone: pair every measured conclusion with documentation or source that explains the
  mechanism, and check that the metric measures what the conclusion claims.
- Every number is a calculation: middle values, differences, ratios and unit conversions go through a calculator
  tool, never mental arithmetic or an unchecked script printout. Without one, report measured values only.
- Check reasoning against every consequence, not only the obvious one, and test the path the platform actually
  uses (Ibis plans run as compiled SQL on plain DuckDB, so test Ibis-compiled SQL on DuckDB).

## Decision sheets

- One topic per sheet. Open with the current record (a starting point, not a constraint) and the planned points.
- Present one point at a time, with its sub-points: options, a recommendation and the deciding constraint. Wait
  for the decision before the next point.
- Every proposal carries its reasoning and its alternatives, each with its cost; compact never means bare.
- Name choices made by omission as explicit points: what was left open, why, and what it does not preclude.
- Decisions about deferred features wait with those features. Keep the initial scope simple, and present the
  simple option honestly beside the efficient one.
- No repository or GitHub edit until a decision is confirmed. When challenged, re-examine honestly and say
  plainly what was wrong; when asked, re-present only what is still to decide.
- Run the spikes a question needs before deciding. Comparisons with other software stay in chat and sheets.
- A structure is not settled until every field passes this checklist:
  - every consumer in the record and what it uses the field for;
  - whether it is derivable from other properties;
  - whether optionality, or several ways of doing one thing, have a stated rule;
  - whether a storage-, engine- or format-specific fact leaks into a generic layer;
  - every path that touches it, including ones that bypass the obvious path;
  - a non-tabular case and a non-S3 case.
- When proposing a mechanism:
  - say how it is accounted for, not only that it bounds something;
  - state the general rule and test it on every variant of the shape, never an example's grouping;
  - when deferring an option, say what problem it solves and whether the rest covers it;
  - compare with how other systems do it early;
  - say where each piece lives, and check it against the record's boundaries;
  - rename a concept as soon as its name clashes with another.

## Design principles

- **One way per concept.** A structure never declares several inconsistent ways of doing one thing without a rule
  for which applies. Check every structure from its consumer's side: what does a node, an implementation or the
  runtime actually receive, and is there exactly one answer or a stated precedence? A format type is like a parent
  class declaring what is general to all its implementations; an implementation is a subclass declaring what is
  specific to its encoding and storage.
- **Design for every format type.** Generic structures (format types, implementations, connectors, what `open`
  and `encode` receive, storage access, errors) serve every format type; tabular is one instance. A first slice's
  scope limits what is implemented, never the shape of the design. Test generic choices against a non-tabular case
  (BAM file groups, JSON, images, an API source).
- **The platform refuses only what breaks the platform.** It enforces only rules whose violation breaks its own
  invariants. Anything that only affects a user's own workflows or data is the user's decision: the platform may
  detect and report it, and protection is opt-in.
- **No special cases for one engine.** The runtime never inspects an engine's exceptions.

## Spikes and benchmarks

- Write pass criteria before running, fix every prediction before data flows, take constants from separate
  calibration runs, and report a formula that misses as missing; never refit it to the run. Label anything added
  after seeing data as such.
- Run three interleaved rounds, one process per run, and report middle values. Development machines are noisy:
  discard disturbed runs and say so. Note the machine's state; a comparison across states (for example, before and
  after a suspension) is invalid, and so is comparing a truncated run with a complete one.
- Measure memory as the cgroup working set (`memory.current` − `inactive_file`) in Linux containers and as private
  bytes on the Windows host. Run memory spikes with `--memory-swap` equal to `--memory`: without it a container
  gets as much swap as memory, and the kernel swaps instead of killing.
- Set pyarrow's CPU and I/O pools explicitly: containers see all host cores, whatever `--cpus` says.

## The local working folder

`local_testing/` is gitignored and holds everything that supports the work but is not part of the codebase:

- reusable tools and scripts, such as a trace reader and a script that searches session transcripts;
- spikes, one folder per issue (`spikes-<issue>/`), each with a `README.md` indexing every script (the question
  it answers, how to run it, its result) and the raw outputs beside the scripts;
- decision sheets (`sheet-<issue>-<topic>.md`), with pass criteria written before running and the results;
- drafts of GitHub edits until they are approved and posted;
- continuation prompts for the next session, deleted once read.

Reuse what is already there before writing a new script, and extend an existing spike script with a new mode
rather than copying it. Nothing the codebase needs goes there, and nothing there is committed.

## Presenting work

- Lead with the answer, keep it compact, and end with numbered items to decide.
- Correct earlier misstatements plainly, and name the terms you introduce as your own.
- Say which claims are verified and how; mark the rest unverified.
