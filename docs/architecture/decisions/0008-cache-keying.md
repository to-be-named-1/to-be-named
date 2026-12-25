# 8. Cache keying

Date: 2026-10-11
Applies to: platform.controlPlane, platform.unitRuntime

## Status

Accepted

Amended by [47. Control-plane structure](0047-control-plane-structure.md)
Amended by [71. Storage layout and file checksums](0071-storage-layout-and-file-checksums.md)
Amended by [81. File revisions and read checks](0081-file-revisions-and-read-checks.md)

## Context

**Hybrid cache key** (D8). Input-addressed keys give a plan before the run; content-addressed keys give early cutoff. Canonical hashing costs a re-read, hence the 1 GB default threshold; byte digests cost nothing where they are streamed during the write.

**Cache keys chained through nodes** (D8). Keys chained through units depend on how nodes happen to be grouped, and automatic fusion moves unit boundaries whenever the policy, a pinned boundary or a resource ceiling changes, which would cause misses without any change in computation. Keys of intermediates are computed at plan time and never stored, so fusion's savings in storage and I/O are kept.

As first recorded, keys were chained through units, from each unit's semantic fields and the keys of its upstream units.

## Decision

Hybrid. Every node gets an **input-addressed** key, built from its own semantic fields plus the keys of the nodes feeding it, so what is expected to rerun is known before the run starts ([D47](0047-control-plane-structure.md)). Artifacts small enough to hash cheaply also get a canonical **content hash** when written; where every stored input a node depends on carries one, it gets a second, content-addressed key. Only outputs stored at unit boundaries are looked up and stored under their keys: a unit is skipped if every one of its stored outputs is found under either key, and on a miss its outputs are stored under both.

- **Node-level chaining.** Keys of intermediates inside a unit are computed at plan time and discarded, never stored or looked up, so fusion's savings are unaffected, and the key of a stored output does not change when automatic fusion regroups nodes ([D33](0033-automatic-fusion.md)).
- **Follows.** Early cutoff where it is cheap: an upstream unit that reran but produced identical output no longer forces expensive downstream work to repeat.
- **Follows.** A lookup is a lookup, not a check — caching trusts that a unit is a function of its key. Confirming that a rerun matches is the job of verification runs ([CORE 5.7]({workspace}/documentation#3)).
- **Altered inputs.** A run that read a file whose size or revision differed from those recorded, and proceeded, neither looks up nor stores its outputs, or any output whose key chains through them, since their keys name the recorded content ([D81](0081-file-revisions-and-read-checks.md)).
- **Secrets.** A node reading a secret parameter takes a key unique to its run, so it is never served from cache; outputs downstream of it are reused only through the content-addressed key, where its output came out identical ([D57](0057-node-type-contract.md)).
- **Byte digests.** A SHA-256 checksum is computed for every file written through the platform's storage layer, at negligible cost because it is streamed alongside the write, and the full-object checksum a store keeps of a file is recorded beside it; no file is read back to compute one unless its dataset's owner asks for it ([D71](0071-storage-layout-and-file-checksums.md)). No threshold applies.
- **Threshold.** Canonical content hashing — which may require re-reading and sorting — applies by default to artifacts up to **1 GB**. This is an initial default to be tuned from measurements during development, and configurable per project.
- **Overrides.** A node or dataset may opt in to canonical hashing above the threshold where downstream work is expensive enough to justify it, or opt out below it.
- **Expected reuse.** What will rerun is shown before the run as expected reuse, computed from the keys known at run start ([D47](0047-control-plane-structure.md)). The lookup made when each task run is created is authoritative, since keys that depend on value outputs or content hashes exist only then and a cached output may expire or appear in between.

## Follow-ups

- Tune the 1 GB canonical-hashing threshold from measurements.
- Caching nodes that read secrets, keyed by a fingerprint of each value that the agent computes at planning with a key held only in the data plane, the value held for the attempt.
