## Proposals

Proposals raised and not yet confirmed; a confirmed proposal becomes a decision or an amendment to one.

### Replica registration and session timings (amends D64)

[D64]({workspace}/decisions/Platform#64) requires a replica's registration to prove possession of the replica key, has every request's signature cover a nonce and every response carry the current one, and leaves to configuration the heartbeat interval and the lifetime of a replica key. It does not say how possession is proven, where the nonce and the control plane's signing keys travel, or which side sets the timings. Proposed:
- **Proof of possession.** A field of the registration request: the Ed25519 signature, by the replica key, over a fixed context string followed by the enrollment identifier, the replica identifier and the replica's public key, each preceded by its length as a 4-byte big-endian integer. It does not depend on the implementation of HTTP Message Signatures. The alternative is a second signature on the request, by the replica key, beside the enrollment key's. A rotation of the control plane's root key is signed the same way, over a context string of its own followed by the new key.
- **Nonces and signing keys.** The nonce, and the delegation of the control plane's current signing key, travel with the signatures in HTTP headers, never in protobuf messages, so that the signing wrapper around ConnectRPC handles them for every call. The alternative is a field in every response.
- **Session timings.** The control plane sets the heartbeat interval and the lifetime of a replica key and returns them in its answer to a registration, so that they are configured in one place. The alternative is each agent's own configuration, kept in step with the control plane's by hand.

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
