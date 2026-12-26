"""Record what the reader of Python node code produces, as the snapshots its tests compare against.

    make ir-corpus                                    every case
    uv run python tools/python/update_corpus.py CASE  only the cases named, each by its folder

This is a helper for writing cases, not a check. The cases are ordinary Python files under ir/conformance/v0/python/,
and beside each stands a snapshot of what the reader produced for it when someone reviewed it: the node-type documents
of a valid case (expected/<function>.yaml), the errors of an invalid one (errors.yaml). The reader's tests, which
`make py-check` runs, compare every later version of the reader with these snapshots, and so report any change in its
behavior.

What the tool cannot judge, and the author and the reviewer must:

- Invalid cases: list the codes you expect in errors.yaml, from docs/ir/03-node-types.md and not from the reader's
  output. The tool fills in the places, and writes nothing when the reader finds other codes. The places come from the
  reader, so check them.
- Valid cases: the whole document comes from the reader, so read it against the specification.

After changing the reader, run its tests BEFORE this tool. The tool records whatever the reader does now, mistakes
included: run first, it replaces the snapshots that would have shown the mistake, and the tests then pass. When a test
fails:

- if you did not mean to change that behavior, fix the reader and leave the snapshot alone;
- if you did, run this tool and commit the snapshots with the change to the reader, so that a reviewer sees both.

The tool lists every snapshot it changes. After a change to the reader, each one needs a reason.
"""

import sys
from collections import Counter
from pathlib import Path

import yaml

from shadouf.ir.reader import read

CORPUS = Path("ir/conformance/v0/python")


def write(path: Path, header: str, data: object, *, recorded: bool) -> list[str]:
    """Write a snapshot, and return a line about it if it is new or different from the one recorded before."""
    content = (header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120)).encode("utf-8")
    if path.is_file() and path.read_bytes() == content:
        return []
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(content)
    return [f"{'changed' if recorded else 'new'}: {path.as_posix()}"]


def update_valid(case: Path) -> tuple[list[str], str | None]:
    reading = read(case, kind="node_type")
    if reading.diagnostics:
        return [], f"{case.as_posix()}: a valid case has errors:\n    " + "\n    ".join(map(str, reading.diagnostics))
    written: list[str] = []
    for contract in reading.contracts:
        header = f"# The document that {contract.module}:{contract.function} produces.\n"
        document = contract.document(image="platform-base")
        snapshot = case / "expected" / f"{contract.function}.yaml"
        written += write(snapshot, header, document, recorded=snapshot.is_file())
    return written, None


def update_invalid(case: Path) -> tuple[list[str], str | None]:
    errors = case / "errors.yaml"
    stated = yaml.safe_load(errors.read_text(encoding="utf-8")) if errors.is_file() else []
    expected = Counter(entry["code"] for entry in stated or [])
    diagnostics = read(case, kind="node_type" if case.parent.name == "node_types" else "code_node").diagnostics
    found = Counter(str(d.code) for d in diagnostics)
    if found != expected:
        lists = f"states {sorted(expected.elements())}, the reader finds {sorted(found.elements())}"
        return [], f"{case.as_posix()}: errors.yaml {lists}"
    entries: list[dict[str, object]] = []
    for d in diagnostics:
        entry: dict[str, object] = {"code": str(d.code), "path": d.path.as_posix()}
        # Parsers place syntax errors differently, so the corpus gives them by code and file only.
        if d.code != "syntax.invalid":
            entry |= {"line": d.line, "column": d.column, "node": d.node, "field": d.field}
        entries.append(entry)
    header = "# The errors that this case's files produce, by code and location.\n"
    # A new case states only codes: nothing was recorded for it before.
    return write(errors, header, entries, recorded=any("path" in entry for entry in stated or [])), None


def main(arguments: list[str]) -> int:
    cases = [Path(a) for a in arguments] or [*sorted(CORPUS.glob("valid/*")), *sorted(CORPUS.glob("invalid/*/*"))]
    written: list[str] = []
    refused: list[str] = []
    for case in cases:
        lines, problem = (update_valid if case.parent.name == "valid" else update_invalid)(case)
        written += lines
        refused += [problem] if problem else []
    print(*written, *refused, sep="\n", end="\n" if written or refused else "")
    changed = sum(line.startswith("changed") for line in written)
    print(f"{len(cases)} cases: {len(written) - changed} new snapshots, {changed} changed, {len(refused)} refused")
    if changed:
        print("A changed snapshot records new behavior of the reader: check each in `git diff` before committing it.")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
