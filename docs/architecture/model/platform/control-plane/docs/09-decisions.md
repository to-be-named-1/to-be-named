## Decisions

| Decision | What it settles for this container |
|---|---|
| [D1]({workspace}/decisions/Platform#1) | Nodes are not the unit of dispatch: the planner fuses them into execution units |
| [D2]({workspace}/decisions/Platform#2) | Structured control flow: the compiler checks it, and the run trace stays acyclic, a loop running unrolled or inside one unit |
| [D3]({workspace}/decisions/Platform#3) | The platform's own IR and orchestrator: the control plane owns control flow and state and dispatches units to backends; a whole workflow without loops can be exported to Argo or Airflow |
| [D4]({workspace}/decisions/Platform#4) | Datasets as domain objects with versions, partitions and owners; managed or external; storage targets; uploads |
| [D5]({workspace}/decisions/Platform#5) | Tenant identifier on every entity; capabilities likely to be commercial (authentication, access policy, audit sinks, AI providers) behind extension interfaces |
| [D7]({workspace}/decisions/Platform#7) | Tiers per run from the weakest node on each path, static ceilings, Reproducible only through verification, decay |
| [D8]({workspace}/decisions/Platform#8) | Hybrid cache keys chained through nodes, lookups only at unit boundaries, expected reuse before the run and the authoritative lookup at task-run creation |
| [D9]({workspace}/decisions/Platform#9) | Cache reuse within a project by default, across a tenant's projects by opt-in under the permission check, never across tenants |
| [D10]({workspace}/decisions/Platform#10) | Column-level lineage derived wherever a node's work can be analyzed, otherwise declared or task-level, each column labeled |
| [D12]({workspace}/decisions/Platform#12) | The streaming seams: a neutral execution concept, health from lease renewal, execution modes declared by node types, recorded position ranges, caching as a policy |
| [D13]({workspace}/decisions/Platform#13) | Partitioning and intervals validated against each other, single producers, partition dependency functions |
| [D14]({workspace}/decisions/Platform#14) | Inputs resolved once per run under snapshot isolation, pinning and coherent reads, protection of inputs in use |
| [D15]({workspace}/decisions/Platform#15) | Publication staged per attempt and made current by one catalog commit, publication groups, partially published external targets |
| [D16]({workspace}/decisions/Platform#16) | Per-input readiness policies, waiting without compute, degraded outputs cascading with their cause |
| [D17]({workspace}/decisions/Platform#17) | Dataset families behind one plugin interface; models as a dataset type |
| [D18]({workspace}/decisions/Platform#18) | Format types, pinned implementations and bindings, allowed implementations per project |
| [D19]({workspace}/decisions/Platform#19) | Fixed dataset names over immutable identifiers |
| [D20]({workspace}/decisions/Platform#20) | Backfills committed per interval with downstream work coalesced, atomic restatements, lower priority than scheduled work |
| [D21]({workspace}/decisions/Platform#21) | The planes: the control plane holds pointers, never bulk data, runs no untrusted code, and alone makes a result current |
| [D23]({workspace}/decisions/Platform#23) | Identity-addressed artifact paths and manifests in the catalog, collection by marking |
| [D24]({workspace}/decisions/Platform#24) | Requests to make a dataset current, planned over the project's dataset graph |
| [D25]({workspace}/decisions/Platform#25) | Engine selection by data location: pushdown, the extraction cap, repartition steps and the plan's stated reasons |
| [D26]({workspace}/decisions/Platform#26) | Explicit placement with recorded reasons, location records and cache eligibility, kept for placement constraints |
| [D28]({workspace}/decisions/Platform#28) | Connection policy within which pushdown is placed, query and job tagging, and plan pinning |
| [D29]({workspace}/decisions/Platform#29) | Agents pull work in every deployment, so the server never calls a backend's API |
| [D30]({workspace}/decisions/Platform#30) | Isolation of tenants and projects on every path that reads, writes, caches or leases |
| [D31]({workspace}/decisions/Platform#31) | The execution state model: runs, task runs and attempts with phase and outcome, failure classes, the checkpoint slot, holds and approvals |
| [D32]({workspace}/decisions/Platform#32) | Units as one container with engine segments; nodes bound to an engine at planning |
| [D33]({workspace}/decisions/Platform#33) | Fusion separated into deterministic legality and a replaceable policy, with its version recorded on every plan |
| [D34]({workspace}/decisions/Platform#34) | The capacity check: observed sizes, memory classes, per-unit ceilings and warnings before the run |
| [D35]({workspace}/decisions/Platform#35) | Ephemeral or copied source reads chosen by the author, source versions recorded on every read |
| [D36]({workspace}/decisions/Platform#36) | Reproducibility behaviors opt-in through one project setting; ordinary retention governs; guard rails as overridable warnings |
| [D37]({workspace}/decisions/Platform#37) | Cursors derived from position records committed with the data, the frontier, bootstrap, resets and queueing on cursor-based sources |
| [D38]({workspace}/decisions/Platform#38) | As-of queries over commit history, answered only below the commit watermark |
| [D40]({workspace}/decisions/Platform#40) | The protocol with the data plane: leases with credential scopes and secret references, outage and partition rules, durable commits and message classes |
| [D41]({workspace}/decisions/Platform#41) | The IR's text form and versioning, semantic-model hashing, port types, and CEL expressions evaluated by the control plane |
| [D42]({workspace}/decisions/Platform#42) | How the catalog is persisted: partition versions by validity interval, commit ordering and the watermark, the commit transaction, read records, the control-plane boundary, identifiers and external readability |
| [D43]({workspace}/decisions/Platform#43) | Queues, fair share, admission per capacity domain, scale targets and timings |
| [D44]({workspace}/decisions/Platform#44) | Go, ConnectRPC and cel-go; the transport of the agent protocol |
| [D45]({workspace}/decisions/Platform#45) | Row-level security on the tenant, the authorization layer, roles, drafts, deployment and governed fields |
| [D46]({workspace}/decisions/Platform#46) | Carried state, switch, branch joins, bounded loops with an explicit limit outcome, and loops run unrolled or inside one unit |
| [D47]({workspace}/decisions/Platform#47) | The structure: topology, deployment roles, routing to roles, leadership, bounded contexts, the planner, the run driver and the reconciler |
| [D48]({workspace}/decisions/Platform#48) | Execution mechanics: fencing tokens, write leases held by the task run, the outbox and wake-ups |
| [D49]({workspace}/decisions/Platform#49) | Source probes resolving external versions at run start |
| [D50]({workspace}/decisions/Platform#50) | Development runs: sample and full-scale, selection boundaries, sandboxes as lines, reuse across modes, sampling, development bindings and suppressed side effects, reads bounded by clearance, the best-effort class and a development share |
| [D51]({workspace}/decisions/Platform#51) | Adoption of existing tables and files |
| [D52]({workspace}/decisions/Platform#52) | Agent identity proven by message signatures on every request and response |
| [D55]({workspace}/decisions/Platform#55) | Commits to table-format storage targets made after the platform's commit, by publication units, in version order |
| [D56]({workspace}/decisions/Platform#56) | The envelope and IR version of every committed document, identifiers and generated node keys, node identity across renames, the YAML subset and its data model, and the schema the compiler embeds and validates against |
| [D57]({workspace}/decisions/Platform#57) | The node-type contract the compiler and planner read: languages and plans, ports, typed parameters and the checks on expressions in them, memory classes that node types state, contracts of code nodes derived from their code, derived contracts and compiled plans obtained from the data plane, engine overrides after hard constraints, and how a fused unit's request is combined |
| [D59]({workspace}/decisions/Platform#59) | Column lineage recorded per run and per column, derived, declared or task-level, which the provenance read model serves |
| [D62]({workspace}/decisions/Platform#62) | Sources read through dataset references, observed contracts recorded per environment binding at registration and checked at run start, inputs of compiled plans named in derivation requests, publication by binding outputs to datasets, and no location parameters |
| [D63]({workspace}/decisions/Platform#63) | The Python interface the compiler reads statically, value outputs of plan nodes as expressions, and every output's size measures available to expressions |
| [D64]({workspace}/decisions/Platform#64) | The agent protocol in detail: enrollment and replica keys, sessions and freshness, offers, claims, heartbeats and adoption, sequence numbers and answers, commits, end reports, errors and the version window |
| [D65]({workspace}/decisions/Platform#65) | The unit specification's launch and execution parts, the image labels the dispatcher reads, each pool's certificate authority, side-effect intents, relayed logs and progress for the web application, and sessions as lease holders |
| [D66]({workspace}/decisions/Platform#66) | The exact form of the Python interface its reader for code nodes reads: decorator arguments, markers and their roles, the mapping of annotations onto the parameter profile, output classes, names resolved within a project's code folder, error codes shared with the SDK, and tags in node-type documents |
| [D67]({workspace}/decisions/Platform#67) | The IR schema it embeds and validates against, through the shared package `shadouf.ir.schema`, which the SDK also depends on |
| [D68]({workspace}/decisions/Platform#68) | Code nodes read by the reader of node code in a worker process it owns, under the rules of the IR version that refers to them, within limits on each request |
| [D69]({workspace}/decisions/Platform#69) | Format types, implementations and connectors known from their plugin documents, never their classes; bindings, settings, roles and the contracts each implementation stores checked from them; and outputs in a decoded form bound only to datasets whose implementation encodes them or names an engine format that engines write |
| [D70]({workspace}/decisions/Platform#70) | Every dataset's storage kind and implementation, declarations paired with a connector that reaches the implementation's storage kind, connectors allowed per storage kind, and access narrowed by tokens or mounts, and storage targets admitted after a check of their stores |
| [D71]({workspace}/decisions/Platform#71) | Paths of artifacts and of attempts' staging that follow containment, write access that allows creating and listing files only, and checksums recorded with their algorithms |
| [D72]({workspace}/decisions/Platform#72) | Contracts stored once by the hash of their canonical form, changes classified and reported without enforcement, reviews at registration and publication, declared contracts that hold or fail runs, and expected contracts of eager outputs |
| [D73]({workspace}/decisions/Platform#73) | Intermediate artifacts committed without a dataset version, handed to the units that consume them and kept according to their origin |
| [D74]({workspace}/decisions/Platform#74) | The tabular contract and the types it allows, with their Iceberg types; a field ID kept for every column and nested field of a tabular dataset; projected tables that evolve in place and hold while partitions remain to be rewritten; and engines eligible for a node only where they handle its contracts' types |
| [D76]({workspace}/decisions/Platform#76) | A manifest projection of every managed dataset's current version, driven by the outbox like the Iceberg projection |
| [D78]({workspace}/decisions/Platform#78) | The origin of each node output's contract, stated, derived or observed, determined from the node's properties and never declared |
| [D79]({workspace}/decisions/Platform#79) | The reader of Python node code recognizing the node interface from `shadouf.sdk.nodes`, in a module for each concern of the SDK |
| [D80]({workspace}/decisions/Platform#80) | Contracts read from node code that hold no class of a port's data, and eager ports that take only `ArrowStream` |
| [D81]({workspace}/decisions/Platform#81) | Files identified by size and revision, each dataset's choice of what a failed read check does, runs held on flagged versions, outputs of runs that proceeded on altered content kept out of the cache, and restore and accept as offered jobs |
| [D82]({workspace}/decisions/Platform#82) | Memory classes stated by node types, required in their documents and set for code nodes |
| [D83]({workspace}/decisions/Platform#83) | Boundaries that stream or are held by the runtime |
| [D84]({workspace}/decisions/Platform#84) | Units sized from the limits of their components, stated limits never raised, each engine's budget in the execution part, and escalation of resource exhaustion with each attempt's allocation recorded |
| [D85]({workspace}/decisions/Platform#85) | Implementations of types that name a hub checked for `open` across documents |
| [D86]({workspace}/decisions/Platform#86) | Each unit's memory limit computed from its components' budgets with an overhead and the sampler's margin, one CPU count per unit, escalation to a stated minimum, and the pool settings behind them |
| [D87]({workspace}/decisions/Platform#87) | Development runs whose environment binds no secret they need failed at planning, and production secrets resolved for them only through explicit bindings |
| [D89]({workspace}/decisions/Platform#89) | In the first slice: failed read checks that only fail, workflows with run rules and conditions but no map or loops, one value for each pool setting, and leader election across replicas |
| [D91]({workspace}/decisions/Platform#91) | The text of durations it reads and writes, checked by the platform's own rule, and converted to and from CEL's |
| [D92]({workspace}/decisions/Platform#92) | Code nodes whose decorators, annotations or defaults use a name bound under a condition other than type checking rejected |
| [D93]({workspace}/decisions/Platform#93) | Code nodes whose defaults hold a date or a duration as text, or a date-time, rejected |
| [D94]({workspace}/decisions/Platform#94) | Plugin documents generated by importing plugin classes, and published plugin versions immutable |
| [D96]({workspace}/decisions/Platform#96) | Plans sized from decoded sizes, observed contracts combined by rule, and conflicts reported to owners |
| [D98]({workspace}/decisions/Platform#98) | Format-type documents whose item forms hold the roles of their files, without kinds |
