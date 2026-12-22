# 87. Production secrets in development runs

Date: 2026-12-21
Applies to: platform.webApp, platform.controlPlane, platform.agent, projectMaintainer

## Status

Accepted

Amends [50. Development mode](0050-development-mode.md)

## Context

[D50](0050-development-mode.md) lets a development run's reads fall back to production bindings for logical names its environment does not define, and resolves secrets likewise for those reads. Environment bindings are governed fields that a Project maintainer approves ([D45](0045-isolation-enforcement-and-role-model.md)). Any code in a unit can ask the agent for every secret reference in its attempt's launch part ([D65](0065-unit-specification-and-agent-unit-contract.md)), and the runtime masks only exact values. A fallback read takes one of two routes. A managed dataset is read through storage credentials that the agent mints for the attempt, narrowed to the scope's paths and short-lived ([D65](0065-unit-specification-and-agent-unit-contract.md)), so draft code that takes them reads only what the run may already read. A connection is read through a long-lived secret, so draft code that takes it reads whatever the connection's user can, outside the platform and its clearance check. Whether a `secret` parameter falls back was not stated ([D57](0057-node-type-contract.md)).

## Decision

When a production secret may reach a unit of a development run.

- **Explicit bindings.** A production secret reaches a development unit only through an explicit binding of the run's environment: a connection's secret settings and a node's `secret` parameters resolve only from the chosen environment's bindings. Binding a production secret in a development environment is a governed edit that a Project maintainer approves ([D45](0045-isolation-enforcement-and-role-model.md)); the canvas may offer it as using production's binding.
- **Missing bindings.** A development run whose environment binds no secret it needs fails at planning, before any unit starts, naming the node, the parameter or connection, the logical name and the environment.
- **Managed reads.** Reads of managed datasets keep [D50](0050-development-mode.md)'s fallback, through credentials minted for the attempt.
- **Amends.** [D50](0050-development-mode.md): secrets no longer fall back to production bindings; reads of managed datasets do.

## Consequences

- Draft code in a development run can read no production secret that a Project maintainer has not bound for its environment.
- A development environment needs a binding for each secret its runs use, written once.
- Once bound, a production secret reaches every development run in that environment, not only the change that needed it; narrowing it to a person or a run would need clearance on bindings.
- No approval step precedes a development run that receives a production binding.

## Rejected alternatives

- Secrets falling back to production bindings, as reads of managed datasets do. Draft code in a unit with a production read could ask the agent for the production secret.
- Every fallback read explicit, managed datasets included. Credentials minted for the attempt already give draft code no more than the run's clearance allows.
- Production connections read in a unit that runs no draft code. Every source read would add a unit and its input and output.
- An unbound secret failing when it is first resolved. Earlier units of the run would already have run.

## Follow-ups

- An approval step before a development run receives a production binding.
