## Crosscutting concepts

### Processing engines in practice

Two worked examples showing how the planner applies [D25]({workspace}/decisions/Platform#25) to [D28]({workspace}/decisions/Platform#28) under the bring-your-own-compute model ([D22]({workspace}/decisions/Platform#22)): where each unit runs, what data moves, and why. Figures are indicative.

#### Retail · warehouse and file data

A retailer keeps orders and customers in Snowflake, web events as Parquet in its own bucket, and a small store-to-region mapping uploaded through the browser. One workflow builds a daily sales table, a customer-activity feature table and a model.

| Dataset | Location | Size | Role |
|---|---|---|---|
| `raw.orders` | Snowflake | about 12 GB per daily partition | input |
| `raw.customers` | Snowflake | about 2 GB, 14 columns | input |
| `ref.store_regions` | Object storage (upload) | 3 MB | input |
| `raw.web_events` | Object storage (Parquet) | about 40 GB per daily partition | input |
| `curated.daily_sales` | Storage target: Snowflake | small | output |
| `features.customer_activity` | Storage target: object storage | small | output, read by training |

> *Diagram: Retail plan: Snowflake reduces orders and customers by pushdown and the reduced results are extracted into execution units on customer compute; the uploaded mapping and the web events are read from object storage; daily sales is published back to Snowflake and the feature table to object storage, from which training reads.*
>
> **Retail plan.** Each warehouse's share of the work is reduced by pushdown and only the result is extracted into units on customer compute. The uploaded mapping is never copied into Snowflake: the join that needs it runs in-process. **curated.daily_sales** is written to Snowflake only because Snowflake is its storage target.

| Unit | Engine and location | Reason |
|---|---|---|
| U1 | Snowflake query, then Ibis on DuckDB | The filter and the customer join are pushed down because both inputs are in Snowflake. The join with `ref.store_regions` spans locations, so the reduced result is extracted and joined in-process. The plan suggests storing `ref.store_regions` in Snowflake, which would let U1 run as one pushed-down query. |
| U2 | Snowflake query, then Ibis on DuckDB | Only 3 of 14 customer columns are extracted after pushdown. Sessionization by inactivity gap is expressible with window functions, so under Ibis first ([D27]({workspace}/decisions/Platform#27)) it chains with the join and aggregation into one DuckDB segment. |
| U3 | Python | A training code node, reading the published feature table. |

| Variation | Effect on the plan |
|---|---|
| A · mapping stored in Snowflake | The owner gives `ref.store_regions` Snowflake as its storage target. U1 becomes a single pushed-down query, nothing is extracted, and the result is written inside Snowflake. |
| B · extraction over the cap | If the reduced orders data exceeds the configured extraction cap, the plan stops and asks the author instead of proceeding, and repeats the suggestion of variation A ([D25]({workspace}/decisions/Platform#25)). |
| C · 2 TB of events per day | The partition fails the planner's capacity check ([D34]({workspace}/decisions/Platform#34)). Sessionization groups by customer while the data is partitioned by day, so the planner inserts a repartition step: about 256 buckets of 8 GB by customer, with U2 fanned out per bucket and the extracted customer columns read by every bucket ([CORE 2.26]({workspace}/documentation#3)). |

A variation in which `raw.customers` may not leave Snowflake applies only once placement constraints are introduced ([D26]({workspace}/decisions/Platform#26)).

#### Genomics · non-tabular data

A research group aligns and calls variants for 40 sequencing samples on its own HPC cluster, then joins the results with a small clinical spreadsheet and produces a report. Nothing in the flow touches a warehouse.

> *Diagram: Genomics flow: FASTQ files are read in place and aligned, variant-called and converted by containers on the customer's HPC cluster, fanned out by sample and by genomic region; the Parquet results are joined with an uploaded clinical file on DuckDB and reported in Python on the customer's Kubernetes cluster.*
>
> **Genomics plan.** One workflow, three kinds of code (container commands, Ibis on DuckDB, Python) and three ways of parallelizing: by item (40 samples), by split within an item (24 regions read through the BAM index), and a single unit for the join and report. Each unit's backend is chosen separately, all of it on customer infrastructure.

| Step | Code and backend | Parallelism and reason |
|---|---|---|
| Align | BWA container command, HPC agent | Fan-out by item: one unit per sample. The FASTQ files are registered in place rather than uploaded ([D4]({workspace}/decisions/Platform#4)). |
| Call variants | GATK container command, HPC agent | Fan-out by split: the BAM implementation reports splits through the BAM index, giving 24 regions per sample ([CORE 6.19]({workspace}/documentation#3)). BAM and index travel together as one file group ([CORE 6.16]({workspace}/documentation#3)). |
| Convert | bcftools container command, HPC agent | Fan-out by item, producing Parquet so that the next step can treat the variants as tabular data. |
| Join | Ibis on DuckDB, Kubernetes | Both inputs are files on object storage, so the join runs in-process ([D25]({workspace}/decisions/Platform#25), [D27]({workspace}/decisions/Platform#27)). |
| Report | Python, Kubernetes | A single unit producing the summary report. |

### Dataset lifecycle

What it means in practice for datasets to be first-class objects rather than the outputs of runs: the properties a dataset carries, how versions are published, how state is tracked per partition, and what becomes possible once the platform reasons about data rather than about pipeline invocations. The section elaborates [D4]({workspace}/decisions/Platform#4) and the data-lifecycle decisions [D13]({workspace}/decisions/Platform#13) to [D16]({workspace}/decisions/Platform#16), [D19]({workspace}/decisions/Platform#19), [D20]({workspace}/decisions/Platform#20) and [D24]({workspace}/decisions/Platform#24). Figures are numbered within the section.

#### 1 · What a dataset carries

A dataset is an aggregate with its own identity and lifecycle. The distinction from an artifact is the whole point: an **artifact** is an output, often temporary, kept as its origin's retention says ([D73]({workspace}/decisions/Platform#73)); a **dataset version** is a published asset with an owner, a contract and consumers. Every dataset version is an artifact or a reference; most artifacts never become dataset versions.

> *Diagram: A dataset object with identity, contract, policy and state on the left, its ordered versions in the center, and each version's materialization on the right.*
>
> **Figure 1.** **Anatomy.** The dataset carries identity, contract and policy that outlive any run. Each version is one materialization, and a version is either **managed** (bytes in the platform's artifact store) or **external** (a reference to data the platform does not own). Both are the same kind of object; only the pointer differs.

- **Identity.** A stable name, owner, description and tags that survive the deletion of any pipeline that writes to it.
- **Contract.** What the dataset's data is, stated under its format type's contract schema: for tables, columns and their types. A contract is observed or declared by the owner; changes are classified and reported, and only a declared contract is enforced ([D72]({workspace}/decisions/Platform#72)).
- **Versions.** An ordered sequence of materializations. Each records its producing run, the input positions consumed, its statistics and its state.
- **Partitions.** Addressable subdivisions of a version, each with independent state, lineage and rerun.
- **Materialization policy.** Managed (written, versioned and retained by the platform, on its storage or the customer's, [D4]({workspace}/decisions/Platform#4)) or external (a reference to a warehouse table or bucket the platform does not own).
- **Declared reads and writes.** Nodes declare the datasets they consume and produce; lineage and permissions follow from those declarations.
- **Freshness expectation.** A stated currency requirement, which makes staleness measurable independently of whether a schedule ran.
- **Classification and retention.** Data classification, retention period and erasure obligations, propagated to derived datasets along lineage.
- **Consumers.** The set of pipelines, datasets and models that read it — the basis for impact analysis before a change or deletion.

#### 2 · Publication

Publication is the moment an artifact becomes part of a dataset's history. It is also where a declared contract is checked, which is what allows a consumer to depend on a dataset rather than on the pipeline that happens to write it. The binding is declared once — a node's output is bound to a named dataset — and every subsequent run of that node publishes automatically; publication is not a manual step performed per run.

- **Declared binding.** The normal case. An output port is bound to a dataset in the node configuration and in the text definition. Each run publishes a new version of the partitions it wrote.
- **Gated publication.** For sensitive or heavily consumed datasets, a version becomes current only after a passing quality gate or an approval, using the same externally resumed execution state as an approval step.
- **Manual promotion.** An artifact from an exploratory run is promoted into a dataset after the fact, which is how a useful one-off becomes a maintained asset.
- **Unbound outputs.** Everything else remains an artifact bound to no dataset: recorded for the units that read it and for inspection, kept as its origin's retention says, and never a dependency for another pipeline ([D73]({workspace}/decisions/Platform#73)).

> *Diagram: A task run produces an artifact, which is validated against the dataset's declared contract and either becomes a new version or is refused.*
>
> **Figure 2.** **Publication.** An artifact is an output kept as its origin's retention says; a dataset version is a published asset. Publication validates the artifact against the dataset's declared contract, if it has one, assigns the next version, records lineage and notifies consumers. An output that breaks a declared contract fails the producer rather than corrupting the consumer.

#### 3 · Versions and partitions

State lives at the partition level. This is what separates a dataset model from a folder of files, and it is what makes backfills, partial reruns and incremental caching expressible. Partitions and versions are independent axes and are easily confused: a partition is *which slice* of the data, a version is *state over time*. Partitions are not sub-versions, and versions are not created only by structural change — a routine daily run that adds one day of data produces a new version with an unchanged schema.

> *Diagram: A grid of dataset partitions by date, each marked available, stale, not yet materialized or failed, with staleness propagating downstream.*
>
> **Figure 3.** **Partitions.** State is tracked per partition, not per dataset. A change to one upstream partition marks exactly the downstream partitions that depend on it, which is what makes partition-level rerun and backfill possible without recomputing history.

> *Diagram: A grid with partitions across and snapshots down, showing that each publication creates a snapshot which reuses unchanged partition versions and points at newly written ones.*
>
> **Figure 4.** **Two axes.** A **partition** is a slice of the key space, fixed by the partitioning scheme. A **version** is state over time. Every successful publication creates a new snapshot, whether or not anything structural changed; the snapshot reuses the partition versions it did not touch. A change of contract is a third, separate property, recorded and classified on the version.

> *Diagram: States of a dataset version: declared, materializing, available, superseded, expired, with a quarantined branch when a quality gate fails.*
>
> **Figure 5.** **Version states.** Versions are immutable once available; a correction produces a new version rather than editing an old one. Superseded versions stay readable so that historical runs remain re-executable until retention removes them — the point at which affected runs decay to Traceable. A quarantined version may later be released by an override ([D31]({workspace}/decisions/Platform#31)).

#### 4 · Contract and expectation

Both the contract and the freshness expectation are declared by the dataset owner, with observation used to avoid imposing ceremony on exploratory work.

- **Observed contract.** Default for a new dataset. The contract is recorded as observed, offered for review when the dataset is registered or first published, and each change is recorded, classified and reported, with the plans that read it built again ([D72]({workspace}/decisions/Platform#72)).
- **Declared contract.** Stated by the owner, normally when another pipeline begins consuming the dataset. Publications are validated against it, and data that no longer matches it holds the runs that read it until the owner reviews the change, or fails them, as the declaration states. The platform enforces no compatibility rule of its own: whether a change is acceptable is the owner's judgment ([D72]({workspace}/decisions/Platform#72)).
- **Freshness expectation.** An optional declared target and maximum lateness. Where none is declared, a default is derived from the production schedule. Breaches raise alerts and mark the dataset stale in the catalog, independently of whether a scheduled run occurred.
- **Where it is defined.** In the interface and in the text definition, since dataset declarations round-trip to version control with the rest of the pipeline definition. A change to the contract, classification or retention needs the owner's permission wherever it is made ([D45]({workspace}/decisions/Platform#45)).

#### 5 · Lineage

Because reads and writes are declared, the lineage graph is derived rather than maintained by hand, and it records position ranges rather than only identities.

> *Diagram: Lineage alternating between datasets and runs, with reads and writes labeled, and a second row showing column-level lineage labeled derived, declared or task-level per column.*
>
> **Figure 6.** **Lineage.** Because nodes declare what they read and write, lineage is derived rather than documented. Reads record the range of positions consumed, so the graph answers both “what produced this” and “what must change if this changes”. Column-level detail is derived wherever the work of a node can be analyzed, and is otherwise declared or shown as task-level ([D59]({workspace}/decisions/Platform#59)).

#### 6 · Reconciliation

The behavioral consequence of the model: the platform can be asked for a state of the data rather than for the execution of a pipeline.

> *Diagram: A request for a dataset to be current is compared against observed partition state, producing a minimal plan that is dispatched and fed back into observed state.*
>
> **Figure 7.** **Asset-based scheduling.** Making datasets first-class allows a second entry point: instead of invoking a pipeline, a request states the data that should exist. The reconciler derives the minimum work required. Data-triggered scheduling, cross-workflow dependencies and partition-level rerun become the same mechanism.

#### 7 · Governance

Classification, retention and erasure are properties of the asset, so they travel with it. **Classification** here means data sensitivity and handling, not statistical classification: a sensitivity level (public, internal, confidential, restricted) and any special categories that apply (PII, PHI, PCI, export-controlled). It drives masking, access control, retention, residency and erasure obligations.

- **Declared by the owner.** Optionally assisted by automated detection, which proposes candidate classifications for confirmation rather than applying them silently.
- **Inherited along lineage.** A derived dataset takes the highest sensitivity among its inputs by default.
- **Declassification is explicit.** Aggregation or anonymization may genuinely reduce sensitivity, but only an auditable assertion by an accountable owner may lower a classification. It is never an automatic consequence of a transformation.

> *Diagram: An erasure request entering at the raw dataset and cascading through derived datasets to a model flagged for retraining.*
>
> **Figure 8.** **Governance.** A dataset's classification is a property of the asset, so it propagates to everything derived from it. An erasure obligation follows the same edges, which is only tractable because lineage is derived automatically.

#### 8 · End-to-end walkthrough

One dataset, from declaration to deletion, with the figure that illustrates each stage.

1. **Declaration.** The dataset is registered before any data exists: name, owner, contract, classification, retention and freshness expectation. A pipeline may reference it as an output while it is still empty. *(Fig 1)*
2. **First materialization.** A run produces an artifact. Publication validates it against the declared contract, if any, assigns version 1 and records which input positions were consumed. *(Fig 2)*
3. **Incremental updates.** Subsequent runs add or replace partitions. Each publication produces a new snapshot that reuses untouched partition versions; the previous snapshot remains readable and is marked superseded. *(Fig 3, 4, 5)*
4. **Consumption.** Downstream nodes declare the dataset as an input. Lineage is derived from those declarations, and access is enforced against the dataset rather than a storage path. *(Fig 6)*
5. **Staleness.** A change to an upstream partition marks the dependent downstream partitions stale. Freshness is evaluated against the dataset's SLA, not against a schedule having run. *(Fig 3)*
6. **Reconciliation.** A request for the dataset to be current yields a minimal plan: only stale or missing partitions, and only the upstream work they require. *(Fig 7)*
7. **Contract change.** A change to an observed contract publishes, and is classified and reported to the owner and consumers. An output that breaks a declared contract is refused at publication and reported to the producer, leaving consumers on the last valid version. *(Fig 2)*
8. **Governance events.** Classification propagates to derived datasets. An erasure request cascades along the same lineage edges, rewriting, rebuilding and flagging as it goes. *(Fig 8)*
9. **Retention and decay.** Versions expire under the retention policy. Runs whose inputs have expired lose the ability to be re-executed and are reported as Traceable rather than silently unverifiable. *(Fig 5)*
10. **Deprecation.** The dataset is marked deprecated while consumers migrate, then deleted. Consumer lists make the blast radius explicit before deletion occurs.

The model shown here assumes [D4]({workspace}/decisions/Platform#4) (datasets as first-class objects) and the seams recorded in [D12]({workspace}/decisions/Platform#12). Asset-based reconciliation (Figure 7) is recorded in [D24]({workspace}/decisions/Platform#24), within a single project.

### IR

Every definition a project holds, its workflows, layouts, datasets, environments and project settings, is an IR document, as is the description of every node type, format type, format implementation and connector: a YAML file whose values follow JSON's data model, committed to git in git-connected projects and held by the platform otherwise ([D3]({workspace}/decisions/Platform#3), [D41]({workspace}/decisions/Platform#41)). Each document states its kind and its IR version, and names its nodes by readable keys that keep their identity across renames ([D56]({workspace}/decisions/Platform#56)). The compiler in the control plane checks every document against the YAML subset, the schema of its IR version and its semantic rules before compiling it ([D47]({workspace}/decisions/Platform#47)).

The normative detail is the IR specification, `docs/ir/` in the repository, which this documentation does not render; its schema and conformance corpus are in `ir/` ([D67]({workspace}/decisions/Platform#67)).

### Extensibility

Data is reached, interpreted and processed by plugins: node types, format types, format implementations and connectors, each described by an IR document ([D18]({workspace}/decisions/Platform#18), [D57]({workspace}/decisions/Platform#57), [D69]({workspace}/decisions/Platform#69), [D70]({workspace}/decisions/Platform#70)). This section maps how they depend on one another and on the platform, which additions are plugin work and which need a release of the platform, and what a plugin ships with.

#### 1 · Elements and their layers

An element is plugin work where a plugin's document or code defines it, and the platform's where a closed list of the SDK or of the IR's schema defines it.

| Layer | Element | What it consists of |
|---|---|---|
| Plugin | Node type | Its document, its code in one of the languages of node code, ports that name format types, and its image ([D57]({workspace}/decisions/Platform#57), [D63]({workspace}/decisions/Platform#63)) |
| Plugin | Format type | Its document (item forms with the roles of their files, links, contract schema, size measures, hub and preview kinds), its descriptor module with its forms for each language, and its conformance suite ([D18]({workspace}/decisions/Platform#18), [D69]({workspace}/decisions/Platform#69), [D98]({workspace}/decisions/Platform#98)) |
| Plugin | Format implementation | Its document (the type it implements, its categories and storage kinds, patterns, settings, the contracts it stores and its engine formats) and its class, whose bases list the protocols of its capabilities; its storage mapping and the options it gives engines are in its code ([D69]({workspace}/decisions/Platform#69), [D74]({workspace}/decisions/Platform#74)) |
| Plugin | Connector | Its document (the storage kinds it serves, each with its category, address schema and the engines that read and write there themselves, and its connection settings) and its class; connectors that serve one storage kind declare it alike ([D70]({workspace}/decisions/Platform#70)) |
| Platform vocabulary | Engines | DuckDB and Polars ([D25]({workspace}/decisions/Platform#25), [D32]({workspace}/decisions/Platform#32)) |
| Platform vocabulary | Hubs | Arrow ([D69]({workspace}/decisions/Platform#69)) |
| Platform vocabulary | Engine formats | Parquet files, Iceberg and Delta tables and Postgres tables, each with the options the SDK defines for it ([D69]({workspace}/decisions/Platform#69), [D74]({workspace}/decisions/Platform#74)) |
| Platform vocabulary | Storage categories | `files`, `tables` and `service` ([D70]({workspace}/decisions/Platform#70)) |
| Platform vocabulary | Preview kinds | `table` ([D18]({workspace}/decisions/Platform#18), [D69]({workspace}/decisions/Platform#69)) |
| Platform vocabulary | Capabilities | The protocol of each capability of implementations and connectors ([D69]({workspace}/decisions/Platform#69), [D70]({workspace}/decisions/Platform#70)) |
| Platform vocabulary | Annotations of contract schemas | `keyed_by`, `order`, `widens`, `loosens` and `canonical` ([D72]({workspace}/decisions/Platform#72)) |
| Platform vocabulary | Languages of node code | `python`, `sql` and `command`, each with its interfaces and a static reader ([D57]({workspace}/decisions/Platform#57), [D68]({workspace}/decisions/Platform#68)) |
| Platform vocabulary | Parameter formats and error codes | The formats of the parameter profile, and the error vocabulary, each code mapped to a failure class ([D57]({workspace}/decisions/Platform#57), [D69]({workspace}/decisions/Platform#69)) |
| Platform runtime | Engine handling | The translation of engine options, the casts at boundaries and the check when opening ([D69]({workspace}/decisions/Platform#69), [D74]({workspace}/decisions/Platform#74)) |
| Platform runtime | Hub handlers | Each hub's form, in which eager code receives and returns data and engines hand it on ([D69]({workspace}/decisions/Platform#69), [D80]({workspace}/decisions/Platform#80)) |
| Platform runtime | Credential adapters | One for each storage provider, through which the agent mints credentials ([D70]({workspace}/decisions/Platform#70)) |
| Platform runtime | Suite runners | The SDK's testing module runs the suites of format types and connectors, and CI runs the storage conformance suite for each provider ([D69]({workspace}/decisions/Platform#69), [D70]({workspace}/decisions/Platform#70)) |

Dataset declarations, storage targets, administrators' policy and environment bindings bind and allow plugins, and extend nothing ([D18]({workspace}/decisions/Platform#18), [D41]({workspace}/decisions/Platform#41), [D70]({workspace}/decisions/Platform#70)).

#### 2 · Coupling

Elements that never refer to one another meet only at joints, so that each can be added without the others.

| Element | Refers to | Never refers to |
|---|---|---|
| Node type | The format types its ports name, at their versions, and the forms each defines for the node's language; its language; engines only through eligibility, a plan node running on the engines its plan compiles to that handle its contracts' types ([D18]({workspace}/decisions/Platform#18), [D57]({workspace}/decisions/Platform#57), [D69]({workspace}/decisions/Platform#69), [D74]({workspace}/decisions/Platform#74)) | Format implementations, connectors and storage ([D18]({workspace}/decisions/Platform#18)) |
| Format type | Its hub, or none; the platform's preview kinds and annotations of contract schemas ([D69]({workspace}/decisions/Platform#69), [D72]({workspace}/decisions/Platform#72)) | Implementations, connectors, engines and node types |
| Format implementation | The format type and version it implements, whose conformance suite it passes; storage categories, which it may narrow to storage kinds; engine formats, with the options the SDK defines; the protocols of its capabilities ([D18]({workspace}/decisions/Platform#18), [D69]({workspace}/decisions/Platform#69), [D70]({workspace}/decisions/Platform#70), [D74]({workspace}/decisions/Platform#74)) | Connectors, node types, and engines by name |
| Connector | The storage kinds it declares, each in a storage category; the engines that reach each kind; the credential providers it receives ([D70]({workspace}/decisions/Platform#70)) | Format types and implementations: only an implementation interprets data ([D70]({workspace}/decisions/Platform#70)) |
| Dataset declaration | One implementation at an exact version, a storage location and a storage target ([D18]({workspace}/decisions/Platform#18), [D69]({workspace}/decisions/Platform#69), [D70]({workspace}/decisions/Platform#70)) | Node types |

| Joint | Connects | Rule |
|---|---|---|
| Format type | Node types and implementations | A node works with any implementation of the type its port names ([D18]({workspace}/decisions/Platform#18)) |
| Storage category and kind | Implementations and connectors | They pair where the kind's category is among the implementation's categories and, where it names kinds, the kind is one of them ([D70]({workspace}/decisions/Platform#70)) |
| Engine format | Implementations and engines | An engine reads or writes data itself where the storage kind lists it and it handles the implementation's engine format ([D69]({workspace}/decisions/Platform#69), [D70]({workspace}/decisions/Platform#70)) |
| Engine | Connectors, node types and the runtime | Storage kinds list engines, nodes are eligible for engines, and the runtime chooses among the engines both allow ([D57]({workspace}/decisions/Platform#57), [D70]({workspace}/decisions/Platform#70)) |
| Dataset declaration | An implementation and a storage location | A unit reads and writes a dataset through the connector of its storage kind and the implementation it is bound to ([D18]({workspace}/decisions/Platform#18), [D70]({workspace}/decisions/Platform#70)) |

A storage kind's engines are listed by its connectors, which configure each engine for it: a storage kind added by a connector needs no release of the platform, while an engine added to the platform reaches a kind only once its connectors list and configure it ([D70]({workspace}/decisions/Platform#70)). Nodes that deliver to external systems through an implementation's `encode` would make a node type depend on an implementation; that remains open ([D70]({workspace}/decisions/Platform#70)).

#### 3 · What an addition takes

An addition is plugin work where only plugin documents, code and images change; a release of the platform where the SDK, the runtime, the agent or the web application changes; and a release with a new IR version where it adds to a closed list of the IR's schema or specification, since a frozen IR version never changes ([D56]({workspace}/decisions/Platform#56)). A store is admitted by configuration alone.

| Addition | Takes | What changes |
|---|---|---|
| A node type, in an existing language and over existing format types | Plugin work | Its document, code and image, passing the SDK's testing module ([D88]({workspace}/decisions/Platform#88)); its engines follow from its plan ([D57]({workspace}/decisions/Platform#57), [D63]({workspace}/decisions/Platform#63)) |
| An implementation of an existing format type | Plugin work | Its document and class, passing the type's conformance suite; administrators allow it ([D18]({workspace}/decisions/Platform#18), [D69]({workspace}/decisions/Platform#69)) |
| A version of an implementation, such as one with a new setting | Plugin work | A new version; each artifact keeps the settings it was written with ([D18]({workspace}/decisions/Platform#18), [D69]({workspace}/decisions/Platform#69)) |
| A connector for an existing storage kind | Plugin work | It declares the kind alike, lists engines the platform has and configures them, and passes the connectors' conformance suite; administrators allow it ([D70]({workspace}/decisions/Platform#70)) |
| A connector with a new storage kind in an existing category | Plugin work; for storage targets also a release, where the provider needs a credential adapter | The kind serves managed and external data with every implementation of its category, without a release of the runtime ([D70]({workspace}/decisions/Platform#70)) |
| A provider of an existing storage kind, such as another S3-compatible store | Configuration; a release where it narrows access in a new way | It passes the admission check, and enters the support matrix by passing the storage conformance suite ([D70]({workspace}/decisions/Platform#70)) |
| A format type that uses an existing hub, or none | Plugin work, in a bundle | Its document, descriptor module, conformance suite and at least one implementation that passes it ([D69]({workspace}/decisions/Platform#69)) |
| A version of a format type | Plugin work for its publisher | A published version never changes; what a new version means for the implementations and node types of the earlier one remains open ([D69]({workspace}/decisions/Platform#69)) |
| A format type that needs a new hub | A release with a new IR version; not open to third parties | A handler for the hub in the runtime ([D69]({workspace}/decisions/Platform#69)) |
| An engine format | A release with a new IR version | Its options in the SDK, their translation for each engine, and conformance ([D69]({workspace}/decisions/Platform#69), [D74]({workspace}/decisions/Platform#74)) |
| An option of an engine format | A release | Its place in the SDK's options, its translation, and conformance; implementations then map their settings onto it ([D69]({workspace}/decisions/Platform#69)) |
| An engine | A release with a new IR version, then plugin work | The engine in the list of the connectors' schema; the runtime's translation of options, casts and check when opening; compilation of plans and eligibility; conformance through every engine; then each connector whose kinds it reaches lists and configures it ([D57]({workspace}/decisions/Platform#57), [D69]({workspace}/decisions/Platform#69), [D70]({workspace}/decisions/Platform#70), [D74]({workspace}/decisions/Platform#74)) |
| A language of node code | A release with a new IR version | Its interfaces and static reader, and each format type's forms in it ([D57]({workspace}/decisions/Platform#57), [D68]({workspace}/decisions/Platform#68), [D69]({workspace}/decisions/Platform#69)) |
| A storage category | A release with a new IR version | The category, what an item is in it, and the SDK's protocols ([D69]({workspace}/decisions/Platform#69), [D70]({workspace}/decisions/Platform#70)) |
| A capability of implementations or connectors | A release with a new IR version; a release alone where documents do not list it, as with the options implementations give engines | Its protocol, and the runtime's use of it ([D69]({workspace}/decisions/Platform#69), [D70]({workspace}/decisions/Platform#70)) |
| A preview kind | A release with a new IR version | The kind, and how the web application draws it ([D18]({workspace}/decisions/Platform#18), [D69]({workspace}/decisions/Platform#69)) |
| An annotation of contract schemas | A release with a new IR version | The IR specification's rules for classifying changes ([D72]({workspace}/decisions/Platform#72)) |
| A credential adapter | A release of the agent | The adapter, for one storage provider ([D70]({workspace}/decisions/Platform#70)) |

Engines and credential adapters belong to the platform alone: engines form a closed list, and credential adapters are part of the agent.

#### 4 · Bundles and dependencies

| Plugin | Ships with | Must pass |
|---|---|---|
| A third party's format type | Its document, descriptor module and conformance suite, at least one implementation, and optionally node types, among them nodes that convert into the platform's types; it uses a hub the runtime handles, or none ([D69]({workspace}/decisions/Platform#69)) | Its implementation passes the type's suite |
| One of the platform's format types | The same parts, owned by the platform ([D69]({workspace}/decisions/Platform#69)) | The same |
| A format implementation | Nothing else | Its type's conformance suite ([D18]({workspace}/decisions/Platform#18)) |
| A connector | Nothing else | The connectors' conformance suite, for each storage kind it serves ([D70]({workspace}/decisions/Platform#70)) |
| A node type | Nothing else; it pins its image ([D57]({workspace}/decisions/Platform#57)) | — |

A plugin needs installed what it refers to: a node type needs the format types its ports name, at their versions; an implementation needs its format type and a connector of one of its categories or storage kinds; a connector needs only the platform. Other publishers may publish implementations of a third party's format type, each passing its suite, and node types over it, which depend on its bundle ([D69]({workspace}/decisions/Platform#69)). How bundles and plugins are named, versioned and distributed remains open ([S26]({workspace}/documentation#7.25)).

### Testing node types

A node type states properties that the platform relies on but cannot derive from its code. How each property is established, what the SDK's testing module runs for every node type, and what a review of the platform's own node types adds are set out here; the rules and their reasons are in the decisions cited.

#### 1 · The properties a node type states

| Property | Established by |
|---|---|
| Tier ([D27]({workspace}/decisions/Platform#27)) | The first of the four Ibis-first tiers that expresses the node: a portable expression, an engine function, a PyArrow function, or Polars by justified exception |
| Memory class ([D34]({workspace}/decisions/Platform#34), [D82]({workspace}/decisions/Platform#82)) | A run under a memory limit at the lowest thread count the runtime gives its engine ([D86]({workspace}/decisions/Platform#86)) |
| Order and its sort key ([D27]({workspace}/decisions/Platform#27), [D57]({workspace}/decisions/Platform#57), [D83]({workspace}/decisions/Platform#83)) | The testing module's order check over generated data, in which the sort key's values tie ([D88]({workspace}/decisions/Platform#88)) |
| Dialects ([D27]({workspace}/decisions/Platform#27), [CORE 1.12]({workspace}/documentation#3)) | Compiling the plan for each warehouse dialect; execution against warehouses follows pushdown ([S28]({workspace}/documentation#7.27)) |
| Result types ([D74]({workspace}/decisions/Platform#74)) | The types the engine returns against the derived contract, which derivation reports as a note where a cast must narrow ([D57]({workspace}/decisions/Platform#57)) |
| Inputs read twice ([D83]({workspace}/decisions/Platform#83)) | Derivation names them, and the runtime holds them |
| Functions inside plans ([D57]({workspace}/decisions/Platform#57)) | The functions that travel with the derivation result |
| Secrets ([D57]({workspace}/decisions/Platform#57)) | The secret parameters it names, which keep it out of the cache; credentials reach connectors ([D70]({workspace}/decisions/Platform#70)) |
| Seed and side effects ([D57]({workspace}/decisions/Platform#57)) | The parameters the node type names |
| Reproducibility ([D7]({workspace}/decisions/Platform#7)) | Verification alone establishes Reproducible |

#### 2 · What the SDK's testing module runs

The testing module provides the environment in which a node type is tested ([D79]({workspace}/decisions/Platform#79), [D88]({workspace}/decisions/Platform#88)). It generates datasets from the node type's input contracts, each column drawn from a small set of values for its type with nulls among them, and runs on them:

- the order check, four runs over shuffles of one dataset compared as multisets, which reports the rows that differ;
- a note on a node type that returns no rows on every generated dataset;
- the conformance suites of the format types, implementations and connectors involved ([D69]({workspace}/decisions/Platform#69), [D70]({workspace}/decisions/Platform#70)).

Authors add their own datasets, and hints for columns whose format or range the schema cannot give. The platform's node types pass the module's checks, or state why not, before they are published; for other authors the module is a test, never a condition of publication.

#### 3 · Reviewing the platform's node types

A review of the platform's own node types, such as the one the palette's design starts from ([D27]({workspace}/decisions/Platform#27)), adds to the module's checks:

- the candidates and their sources, and a header naming versions, the machine and the inputs;
- criteria and predictions written before running, misses reported as misses, and anything added after seeing data labeled as such;
- the platform's path: compiled plans on the plain engine, and inputs delivered as Arrow streams;
- correctness against an independently computed result;
- memory runs in a Linux container with swap off, three interleaved rounds and one process per run, measuring the working set and spill over both input paths, a failure rerun before it is classified;
- other formulations of a node compared with its own;
- every dialect compiled, execution waiting for pushdown;
- every conclusion paired with documentation or source at the pinned version, never with a test alone;
- findings against the record raised for decision, open questions listed, and the scripts archived with an index.

#### 4 · Where results go

A node type's stated properties go into its document ([D57]({workspace}/decisions/Platform#57)). Rules for writing nodes, such as the forms that spill, go to the design of the palette ([D27]({workspace}/decisions/Platform#27)). A finding that contradicts the record is raised for decision before anything changes.
