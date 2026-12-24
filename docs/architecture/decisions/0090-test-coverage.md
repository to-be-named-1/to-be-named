# 90. Test coverage

Date: 2026-12-23
Applies to: platform

## Status

Accepted

Amends [60. Code layout and tooling](0060-code-layout-and-tooling.md)

## Context

[D60](0060-code-layout-and-tooling.md) names the tools that test each language and has `make` run the same checks locally and in CI. It does not say how much of the code tests must run, so code that no test reaches passes every check. Coverage shows which lines and branches ran, and not whether a test would notice a wrong result: it cannot tell why an invalid document fails validation, whether a rule of the schema is tested at all, or whether the reader of Python node code and the schema, which state many of the same rules separately, agree. The IR schema and its conformance corpus are a contract that several readers share ([D67](0067-shared-ir-schema-package.md), [D68](0068-single-reader-of-python-node-code.md)), so a gap there reaches all of them.

## Decision

How much of the code tests must cover, how it is measured in each language, and how the gaps that coverage cannot see are tested.

- **Rule.** Tests cover all hand-written code of the control plane, the agent, the command-line interface, the Python packages and the web application, and the check of each language fails below 100%. Code that no test can reach is excluded where it stands, with its reason in the same comment; no file of hand-written code is excluded by its path. Tests and generated code are not measured.
- **Entry points.** They are measured as other code is. The `main` function of a Go binary only calls a tested function, and is excluded with that reason.
- **Python.** coverage.py measures lines and branches of every package of the workspace, modules that no test imports included. Review checks that an exclusion states its reason.
- **Go.** `go test` measures statements, not branches: a condition that tests only ever meet one way passes. Each package counts what its own tests run. A script of the repository, on the standard library alone, reads the profile, leaves out files that carry Go's marker for generated code, and fails on a statement that no test runs and on an exclusion without a reason.
- **TypeScript.** Vitest's own V8 coverage measures statements, branches, functions and lines of every source file, imported by a test or not. Review checks that an exclusion states its reason.
- **Where it runs.** `make go-check`, `make py-check` and `make web-check` measure and report; running a language's tests directly measures nothing. CI adds each report to the job's summary, also when tests fail.
- **Invalid IR documents.** Each document that the schema must reject states every cause that the validator reports for it, and `make ir-check` fails when the causes differ. One document may break many rules. Every rule of the schema is broken by some document, except the types of values, the rules that repeat those of the envelope, and rules that cannot fail alone.
- **The reader of Python node code.** Every error it reports has a case in the corpus, and a test of its own only where the corpus cannot hold it, such as the limit on nesting. The corpus's expected files are snapshots of reviewed behavior, against which the tests hold every later version of the reader; `make ir-corpus` writes them from the case folders, and is a helper for authors, never a check.
- **The reader against the schema.** A test generates node files from the types, markers and arguments of the Python interface, and checks that a file read without errors gives a document that the schema accepts and the YAML subset can hold. It lives with the SDK, the one package that may use both.
- **Amends.** [D60](0060-code-layout-and-tooling.md): how much of the code its test tools must cover, and how each language measures it.

## Consequences

- Every pull request brings the tests of the code it adds, or a stated reason.
- 100% in Go proves less than in Python and TypeScript.
- Code that reaches the database or object storage counts only where its tests run in the same check or their profiles are merged.
- The repository maintains the script that reads Go's profile, which a Go release could require to change.
- A type added to the Python interface is added to the generator of the test above, or the test does not cover it.
- `make ir-corpus` records whatever the reader does, mistakes included, so the reader's tests are run before it.

## Rejected alternatives

- A floor below 100%. Untested code passes while the total stays above it, and removing tested code can fail a change that adds nothing untested.
- Coverage of changed lines only. It needs a comparison with the base in every local run and leaves older gaps in place.
- Reports without a gate. Nothing would hold them.
- Leaving out Go statements that only return an error. A wrong error message that no test reaches would pass with nothing stated.
- A third-party program for Go's gate. The one that fits has essentially one maintainer, and what it adds to Go's own measurement is small.
- Go coverage counted across packages. Every test binary would be built with every package.
- Mutation testing as a check. It takes minutes on every run, and each change that no test notices needs a person's judgment; it is run by hand when these tests are reviewed.
- Causes of an invalid document stated in part. A rule that the document breaks without stating it could be removed unnoticed.
- Expected files of the corpus written by hand. Places are counted in bytes and documents run to dozens of lines, so authors would copy them from the reader's output anyway.

## Follow-ups

- Whether Go tests that need Postgres or object storage run inside `make go-check` or apart, with their profiles merged, with the first such package.
