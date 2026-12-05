## Proposals

Proposals raised and not yet confirmed; a confirmed proposal becomes a decision or an amendment to one.

### Replica registration and session timings (amends D64)

[D64]({workspace}/decisions/Platform#64) requires a replica's registration to prove possession of the replica key, has every request's signature cover a nonce and every response carry the current one, and leaves to configuration the heartbeat interval and the lifetime of a replica key. It does not say how possession is proven, where the nonce and the control plane's signing keys travel, or which side sets the timings. Proposed:
- **Proof of possession.** A field of the registration request: the Ed25519 signature, by the replica key, over a fixed context string followed by the enrollment identifier, the replica identifier and the replica's public key, each preceded by its length as a 4-byte big-endian integer. It does not depend on the implementation of HTTP Message Signatures. The alternative is a second signature on the request, by the replica key, beside the enrollment key's. A rotation of the control plane's root key is signed the same way, over a context string of its own followed by the new key.
- **Nonces and signing keys.** The nonce, and the delegation of the control plane's current signing key, travel with the signatures in HTTP headers, never in protobuf messages, so that the signing wrapper around ConnectRPC handles them for every call. The alternative is a field in every response.
- **Session timings.** The control plane sets the heartbeat interval and the lifetime of a replica key and returns them in its answer to a registration, so that they are configured in one place. The alternative is each agent's own configuration, kept in step with the control plane's by hand.

### Attempt references and answers to state-bearing messages (amends D64)

[D64]({workspace}/decisions/Platform#64) numbers state-bearing messages per attempt, has them carry the attempt's tenant, and fixes how a duplicate, an older number, a conflicting message and a message from a replica that is not the owner are answered, without fixing how a message names its attempt or how those answers are shaped. Proposed:
- **Attempt reference.** A message names its attempt by the tenant and the attempt's identifier; the control plane finds the task run and the attempt number from the attempt's row. The alternative is the task run and the attempt number, the fencing token, which names the attempt with two values.
- **Identifiers.** UUIDs travel in their text form, readable in logs and in the JSON encoding. The alternative is 16 bytes.
- **Answers.** Every state-bearing call answers each message with one shared delivery status (applied, already applied, conflict, out of order or not the owner), and with its own result only when the message was applied. The alternative is each call listing the shared cases among its own results.

### Drains, claims of sessions and side-effect checks (amends D64)

[D64]({workspace}/decisions/Platform#64) carries drains on the long-poll and in heartbeats without defining them, numbers state-bearing messages per attempt while sessions are claimed like attempts, has the owner send the hash of an attempt's token in its claim ([D65]({workspace}/decisions/Platform#65)) without naming the hash, and makes the side-effect check of [D65]({workspace}/decisions/Platform#65) state-bearing without fixing its answer. Proposed:
- **Drains.** A drain applies to one replica: it stops claiming new work, keeps running what it holds and acknowledges the drain in its next heartbeat. The alternative is a drain of the whole pool.
- **Claims of sessions.** A session's claim carries no sequence number; a repeated claim by the session's owner is answered claimed again.
- **Token hashes.** The hash of an attempt's or a session's token is SHA-256.
- **Side-effect checks.** A check names its attempt and its step, which node code names uniquely within the task run. The answer states whether the attempt is current and not ended, the step's idempotency key, which the control plane derives from the task run and the step so that every attempt receives the same key, and any intent an earlier attempt recorded for the step.
- **Pool reports.** The pool's reporter states free CPU, memory and GPUs and the number of units submitted and not yet started.

### Credential scopes and secret references in the launch part (amends D65)

[D65]({workspace}/decisions/Platform#65) lists what the launch part of a unit specification holds, including credential scopes, secret references and staging prefixes, without fixing their form. Proposed:
- **Credential scopes.** Each scope is one prefix on one storage target with one access: read, or write, which allows creating and listing objects and nothing else ([D71]({workspace}/decisions/Platform#71)). The alternative groups a storage target's read and write prefixes in one scope.
- **Storage targets in the launch part.** Each scope carries its storage target's identifier, storage kind and base location, so that agents mint credentials without configuration of their own for each storage target. The alternative is each agent configured with the storage targets it serves, kept in step with their registration by hand.
- **Secret references.** A reference is a string the agent's secret manager resolves, such as a path or a resource name, so that the protocol is the same for every secret manager. The alternative is a structured reference naming the secret manager, the secret and its version.

### Unit output passed through the agent, and end reports (amends D64)

[D64]({workspace}/decisions/Platform#64) has commit requests carry each output's dataset, partitions, manifest, contract, quality-gate results and read records, and end reports carry the unit's results as one typed field whose variant depends on the kind of unit. Units write both, and the agent hands them to the control plane without reading them. Proposed:
- **Unit output passed through unread.** Commit requests, checkpoint commits and results travel in the agent protocol as a payload naming its message type and the major of its contract, with the message's bytes, as the execution part does ([D65]({workspace}/decisions/Platform#65)); their messages are defined with the unit's contracts. What units produce then changes with the images the control plane selects, never with an agent upgrade. The alternative types every field in the agent protocol, so that any change to what units produce needs an agent upgrade.
- **Error codes.** The structured error code of an end report is a dotted string, such as `node.import_error`, so that the runtime, the SDK and plugins add codes without a change to the protocol. The alternative is a closed list in the protocol.
- **Measured durations.** The agent measures the pull of the image, the start of the unit and its run.
- **Key rotation.** A rotation proves possession of the new replica key as a registration does, over a context string of its own, so that a registration's proof cannot serve as a rotation's.
- **Concurrent attempts of a session.** A session's launch part states how many attempts it runs at once, one by default ([D50]({workspace}/decisions/Platform#50)).

### Two-level warehouse connection policy (amends D28)

[D28]({workspace}/decisions/Platform#28) states that a connection without compute rights makes pushdown unavailable and the planner extracts instead. In Snowflake, however, reading data at all runs a query on a compute cluster, so a connection with no compute rights cannot be extracted from either. Proposed correction: two levels.
- **Read:** only the queries needed to extract (column selection and row filters), on the named compute cluster.
- **Pushdown:** any transformation the planner pushes down.

Read would be the minimum for any connection the platform uses. Not verified: whether tables stored in Iceberg format can be read directly from their files without Snowflake compute.

### Details recorded in D28 to review

- When a pinned plan can no longer be honored, the run stops before execution until the author accepts a new plan. The alternative is falling back to the new plan with a warning.
- How a credit budget is enforced is attached to [S22](07-open-items.md#7.22) and not yet defined.
- Unit grouping under a pinned plan: compared with the pinned plan and reported, but not enforced, since regrouping changes no cache keys ([D8]({workspace}/decisions/Platform#8), [D33]({workspace}/decisions/Platform#33)). Agreed as the direction; recorded in [D28]({workspace}/decisions/Platform#28) when its review is taken up.

### Repartition key (D25, CORE 2.26)

The planner takes the key from the grouping a node declares. The alternative is that authors place repartition steps themselves.

The first two concern warehouses and are settled when warehouse pushdown is taken up.
