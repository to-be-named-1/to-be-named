# Format types and connectors

What the documents of format types, format implementations and connectors declare, how a format type's contracts are classified and identified, and the tabular format type as a worked example ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md), [D70](../architecture/decisions/0070-connectors-and-storage-kinds.md), [D72](../architecture/decisions/0072-contracts-probes-and-drift.md), [D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md)).

## Plugin documents

A document of kind `format_type` describes one version of a format type, one of kind `format_implementation` one version of an implementation of a format type, and one of kind `connector` one version of a connector. Projects do not commit them, and the rule of locations does not apply to them ([Documents](01-documents.md)).

The SDK generates the documents of format types from descriptor classes, which name no capabilities and no entry point, and those of implementations and connectors from literal attributes of their classes, and CI generates them again and fails where one differs from the document committed. The control plane reads the documents and never the classes, and a document holds only what the control plane decides with before any plugin code runs: whatever only units use, such as the options an implementation gives engines, stays in its code ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md)).

How these documents and node-type documents depend on one another, which additions are plugin work and which need a release of the platform, and what a plugin ships with, are described in the platform documentation, `docs/architecture/documentation/platform/08-crosscutting-concepts.md`, under Extensibility.

- `name` is an identifier ([Documents](01-documents.md)), such as `tabular` or `bam`. Names qualified by a publisher are left to plugin identity ([D56](../architecture/decisions/0056-ir-documents-and-identifiers.md)). A third party publishes a format type only in a bundle with at least one implementation that passes the type's conformance suite ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md)).
- `version` is an integer of at least 1. A document refers to a format type as `name@version`, such as `tabular@1`. A published version of a format type, an implementation or a connector never changes; any change is a new version ([D94](../architecture/decisions/0094-plugin-classes-and-the-values-they-exchange.md)).
- A published version MUST NOT change, its image included; any change produces a new version.
- `title` and `description` are for display and search only.

This chapter does not cover how Python annotations map onto a format type's forms, which [Node types](03-node-types.md) states for tables only; where format-type documents are published; the byte encoding of canonical contracts and the hash that identifies them; what a range of an item is; compatibility between versions of a format type; or sharded items.

## Format-type documents

```yaml
ir_version: 0
kind: format_type
name: bam
version: 1
title: BAM alignments
description: Sequencing reads aligned to a reference, one sample per item.
item_forms:
  bam:
    files:
      alignment: { required: true, count: one }
      index:     { required: false, count: one }
contract:
  type: object
  additionalProperties: false
  properties:
    reference: { type: string }
    sort_order: { enum: [coordinate, queryname, unsorted] }
    sequences:
      type: array
      keyed_by: name
      order: identity
      items:
        type: object
        required: [name, length]
        additionalProperties: false
        properties:
          name: { type: string }
          length: { type: integer, minimum: 1 }
          md5: { type: string, pattern: "^[0-9a-f]{32}$" }
size_measures:
  reads: { description: Aligned and unaligned reads. }
previews: [table]
```

| Field | Meaning |
|---|---|
| `links` | Relations between items of one dataset, such as the two reads of a pair, keyed by link name: each with its `count`, `one` or `many` items, and whether it is `required`. Absent where the type links no items |
| `item_forms` | The item forms the type offers, keyed by the encoding each fixes, such as `bam` or `parquet`: each with its `files`, the roles that the physical files of an item play, keyed by role name, each with whether it is `required` and its `count`, `one` or `many` files; and an optional `description`. Roles have no kind. Absent for a type whose data is never stored as files ([D98](../architecture/decisions/0098-roles-and-item-forms-of-format-types.md)) |
| `contract` | The contract schema: a JSON Schema 2020-12 that every contract of the type satisfies, with the annotations below |
| `size_measures` | The measures, besides bytes, that implementations report for each item, keyed by name, and that the runtime adds up per partition and artifact; every measure is a count of zero or more. Bytes are always reported and never listed: for data stored as files they are the files' sizes, and implementations report them only for other categories ([D96](../architecture/decisions/0096-describing-data-and-observing-contracts.md)) |
| `hub` | The in-memory representation in which eager node code receives and returns the type's data and that nodes sharing a unit hand on: `arrow`, in whose form eager code holds any object that exports an Arrow C stream. Absent for a type that offers only item forms |
| `previews` | The kinds of structured data that `preview` returns for the type, from the platform's vocabulary: `table`, rows of named columns |

An item form gives an item with the references to each role's files, in the encoding it fixes, such as Parquet for tables ([D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md)). Its definition, which the format type's specification and conformance suite state and its document does not, fixes everything its readers observe, such as the types of the files or the dialect of a text format, whichever engine or implementation wrote them; a text form serves only contracts it can represent, and an item form that node code returns is read under its port's contract. A port may accept several item forms in order of preference: files whose stored encoding and settings match one of them pass through unconverted, and others are converted into the first through the hub. Eager node code holds a type's data in its hub's form, plans hold their own inputs, and item forms serve code that needs files: command nodes over any type, and all code over a type without a hub, which offers item forms in its own encodings only ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md), [D80](../architecture/decisions/0080-forms-of-node-code.md)).

### Annotations of contract schemas

A contract schema MAY carry these annotations, which a JSON Schema validator ignores:

| Annotation | On | Meaning |
|---|---|---|
| `keyed_by: <property>` | An array of objects | Its items are identified by that property, unique within the array |
| `order` | An array with `keyed_by` | `display`, the default, where the order of items carries no identity, or `identity`, where it does |
| `widens` | A property | `increasing` on an integer, where a greater value widens; or a list of chains of values, each from narrower to wider, on a property with an `enum` |
| `loosens` | A boolean property | The value to which a change loosens; a change to the other value tightens |
| `canonical: false` | A property | Not part of the contract's identity, such as a description |

The keys of a contract schema, like those of an address schema, keep the order their author wrote: the order of keys that a document's schema sets does not apply within them.

### Canonical form

The canonical form of a contract, whose hash identifies it ([D72](../architecture/decisions/0072-contracts-probes-and-drift.md)), is the contract with:

1. every property marked `canonical: false` removed;
2. every `default` of its schema written out where the property is absent;
3. the items of every array with `keyed_by` and `order: display` sorted by their key, in the order of Unicode code points.

### Classification of changes

A change from one contract to another is classified by comparing their canonical forms, without the properties marked `canonical: false`, property by property:

| Change | Kind |
|---|---|
| An item present only in the new contract, in an array with `keyed_by` | Addition |
| An item present only in the old contract, in such an array | Removal |
| Items of such an array in another order, where `order` is `display` | Reordering |
| A value replaced by a wider one under `widens`; the relation is the transitive closure of every chain | Widening, the reverse a narrowing |
| A value changed to the one `loosens` names | Loosening, the reverse a tightening |
| Any other change of a value, including the order of items where `order` is `identity` | Change to a field that must not change |

A change that consists only of additions that the format type can bridge, such as nullable columns of tables, removals, widenings, loosenings and reorderings can be bridged by reading the older data under the newer contract; the platform enforces no compatibility rule of its own ([D72](../architecture/decisions/0072-contracts-probes-and-drift.md)).

## Format-implementation documents

```yaml
ir_version: 0
kind: format_implementation
name: bam
version: 1
title: BAM
implements: bam@1
image: platform-base
entry_point: implementations.bam.bam:Bam
capabilities: [describe, preview, splits]
categories: [files]
patterns:
  alignment: "{item}.bam"
  index: ["{item}.bam.bai", "{item}.bai"]
```

| Field | Meaning |
|---|---|
| `implements` | The format type and version it implements, as `name@version` |
| `image` | `platform-base` or an image digest |
| `entry_point` | Its class, written `module:Class` |
| `capabilities` | The functions it provides: `describe`, which is REQUIRED and reports the size measures, the observed contract and findings from a quick or a full look ([D96](../architecture/decisions/0096-describing-data-and-observing-contracts.md)); `open`, REQUIRED where the type it implements names a hub; and any of `encode`, `preview`, `profile`, `compare`, `canonicalize` and `splits` |
| `categories` | The categories of storage in which it represents data, any of `files`, `tables` and `service` ([D70](../architecture/decisions/0070-connectors-and-storage-kinds.md)) |
| `storage_kinds` | The storage kinds it is limited to, where its representation belongs to particular systems, such as a database's tables or a service's responses; absent where it serves every kind of its categories |
| `patterns` | For each role its files fill, a pattern or a list of patterns |
| `roles` | Roles beyond those of the item form its storage is, declared as an item form's files are, on which no node can depend; their patterns are in `patterns` |
| `settings` | The settings it takes, keyed by name, as parameter schemas without the formats `column`, `column_selector`, `binding` and `secret` ([Node types](03-node-types.md)) |
| `stores` | A JSON Schema that every contract it can store satisfies, such as a CSV implementation's that excludes binary and nested columns. Absent where it stores every contract of its type. A dataset whose contract does not satisfy it cannot be bound to the implementation |
| `engine_read` | The engine format in which engines read its data themselves, from the SDK's vocabulary: `parquet`, `iceberg`, `delta` or `postgres` |
| `engine_write` | The engine format that engines write for it, a format of files: `parquet`. A table format is written as files, which the connector's `commit_target` then commits |

A pattern is a path relative to a partition's location, in which `{item}` stands for the item key and appears exactly once; `*` matches any characters within one path segment. The key is the part that `{item}` matched, a file's stem or a directory's name, and the files whose patterns match with the same key form one item ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md)). A key is unique within its partition of an artifact, and an item is identified by its partition and its key ([D95](../architecture/decisions/0095-storage-access-of-implementations.md)). Patterns apply to implementations in the `files` category. A dataset's declaration MAY override an implementation's patterns.

Engines read the data in place where the storage kind lists them and `engine_read` names an engine format they read, and `open` delivers it elsewhere ([D85](../architecture/decisions/0085-reading-and-writing-through-implementations.md)). Without `open`, which only an implementation of a type without a hub may lack, the runtime reads the item form from the roles of the items that the manifest or, for external data, discovery lists. Without `encode` or `engine_write`, outputs arrive as item forms in the implementation's own encoding, and an output in a decoded form can be bound only to a dataset whose implementation has one of them ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md)).

A reader MUST reject an implementation in the `files` category whose `patterns` name a role neither its type's item forms nor its `roles` declare, or omit a required role, any implementation whose `settings` break the profile of parameter schemas, and an implementation without `open` of a type that names a hub.

## Connector documents

```yaml
ir_version: 0
kind: connector
name: files
version: 1
title: Files on object stores and filesystems
image: platform-base
entry_point: connectors.files:Files
capabilities: [list, read, write, engine_config, discover, probe]
storage_kinds:
  s3:
    category: files
    address:
      type: object
      required: [bucket, key]
      additionalProperties: false
      properties:
        bucket: { type: string }
        key: { type: string }
    engine_read: [duckdb, polars]
    engine_write: [duckdb, polars]
  filesystem:
    category: files
    address:
      type: object
      required: [root, path]
      additionalProperties: false
      properties:
        root: { type: string }
        path: { type: string }
    engine_read: [duckdb, polars]
    engine_write: [duckdb, polars]
connection:
  endpoint: { type: string, default: "" }
  region: { type: string, default: "" }
```

| Field | Meaning |
|---|---|
| `capabilities` | Its primitives, any of `list`, `read`, `write` and `engine_config`; and its source and target operations, any of `discover`, `probe` and `commit_target` |
| `storage_kinds` | The storage kinds it serves, keyed by name, each declared as below |
| `connection` | The settings of a connection, keyed by name, as parameter schemas without the formats `column`, `column_selector` and `binding` ([Node types](03-node-types.md)); a setting of format `secret` is supplied by a secret provider ([D70](../architecture/decisions/0070-connectors-and-storage-kinds.md)) |

Each storage kind declares:

| Field | Meaning |
|---|---|
| `category` | What the connector's primitives reach on it: `files` at paths, `tables`, or the responses of a `service` to requests |
| `address` | The JSON Schema of an address of that kind. A field of an address that holds a path, such as an S3 key or a filesystem path, is written with `/` |
| `engine_read` | The engines that read data on it themselves: any of `duckdb` and `polars` |
| `engine_write` | The engines that write to it themselves, from the same list. Where none does, the implementation's `encode` writes through the storage layer ([D85](../architecture/decisions/0085-reading-and-writing-through-implementations.md)) |

How firmly a position pins what a store holds, how access to it is narrowed and whether it refuses to overwrite are facts of each storage target and of probes, which no connector document states ([D70](../architecture/decisions/0070-connectors-and-storage-kinds.md)). Storage kinds are named by identifiers, and connectors that serve the same storage kind MUST declare its category and address schema alike; a reader MUST reject a connector whose category or address schema for a storage kind differs from one already registered. An implementation and a connector pair where the storage kind's category is among the implementation's `categories` and, where the implementation names `storage_kinds`, the kind is one of them. A connector to a service reads the bodies of responses, which the implementation's `open` interprets, following cursors from one response to the next. A location is a storage kind and an address of that kind ([D70](../architecture/decisions/0070-connectors-and-storage-kinds.md)).

## The tabular format type

`tabular@1` is the format type of tables ([D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md)).

```yaml
ir_version: 0
kind: format_type
name: tabular
version: 1
title: Tables
description: Rows of named, typed columns.
item_forms:
  parquet:
    files:
      data: { required: true, count: one }
contract:
  type: object
  required: [columns]
  additionalProperties: false
  properties:
    columns:
      type: array
      keyed_by: name
      order: display
      items: { $ref: "#/$defs/column" }
  $defs:
    column:
      $ref: "#/$defs/field"
      required: [name]
      properties:
        name: { type: string, minLength: 1 }
      unevaluatedProperties: false
    element:
      $ref: "#/$defs/field"
      unevaluatedProperties: false
    field:
      type: object
      required: [type]
      properties:
        type:
          enum: [boolean, int8, int16, int32, int64, uint8, uint16, uint32, uint64, float32, float64,
            decimal, date, time, timestamp, string, binary, list, struct, map, "null"]
          widens:
            - [int8, int16, int32, int64]
            - [uint8, uint16, uint32, uint64]
            - [uint8, int16]
            - [uint16, int32]
            - [uint32, int64]
            - [float32, float64]
        nullable: { type: boolean, default: true, loosens: true }
      allOf:
        - if: { required: [type], properties: { type: { const: decimal } } }
          then:
            required: [precision, scale]
            properties:
              precision: { type: integer, minimum: 1, maximum: 38, widens: increasing }
              scale: { type: integer, minimum: 0, maximum: 38 }
        - if: { required: [type], properties: { type: { const: timestamp } } }
          then:
            required: [unit, zoned]
            properties:
              unit: { enum: [ms, us, ns] }
              zoned: { type: boolean }
        - if: { required: [type], properties: { type: { const: time } } }
          then:
            required: [unit]
            properties:
              unit: { enum: [us, ns] }
        - if: { required: [type], properties: { type: { const: list } } }
          then:
            required: [items]
            properties:
              items: { $ref: "#/$defs/element" }
              size: { type: integer, minimum: 1 }
        - if: { required: [type], properties: { type: { const: struct } } }
          then:
            required: [fields]
            properties:
              fields: { type: array, keyed_by: name, order: display, items: { $ref: "#/$defs/column" } }
        - if: { required: [type], properties: { type: { const: map } } }
          then:
            required: [keys, values]
            properties:
              keys: { $ref: "#/$defs/element", required: [nullable], properties: { nullable: { const: false } } }
              values: { $ref: "#/$defs/element" }
size_measures:
  rows: { description: Rows of the table. }
hub: arrow
previews: [table]
```

A contract of `tabular@1` is a schema: its columns, each with a name, a type and whether it may hold nulls, a column being nullable unless it states otherwise. The types are exactly those of the enumeration: every other Arrow type is outside it, and physical variants, such as large and view types, are cast to the listed type when data enters the runtime. Its types are logical: a contract never states a physical encoding, such as a large, view or dictionary variant, and never a writer's metadata. `"null"` is written quoted, since an unquoted `null` is YAML's null.

- `int8` to `uint64` are signed and unsigned integers of 8 to 64 bits, and `float32` and `float64` floats.
- `decimal` holds up to 38 digits, of which `scale`, no greater than `precision`, follow the point.
- `time` is a time of day in microseconds or nanoseconds.
- `timestamp` is in milliseconds, microseconds or nanoseconds. A zoned timestamp is an instant: the contract records that it is zoned but never its zone, so that the same instants written in different session zones have one contract.
- `list`, `struct` and `map` nest these types. A list with a `size` holds exactly that many elements. The keys of a map hold no nulls.

Column order is kept for display and positional outputs, while the canonical form sorts columns and struct fields by name. Stored as files, every item is one data file, `parquet` is its one item form, and rows are its size measure. A column's name or a struct field's name is unique among its siblings.

### Iceberg types

The projection maps each type to an Iceberg type ([D44](../architecture/decisions/0044-minimum-technology-stack.md)):

| `tabular@1` | Iceberg |
|---|---|
| `boolean` | `boolean` |
| `int8`, `int16`, `int32`, `uint8`, `uint16` | `int` |
| `int64`, `uint32` | `long` |
| `uint64` | `decimal(20, 0)` |
| `float32` | `float` |
| `float64` | `double` |
| `decimal` | `decimal(P, S)` |
| `date` | `date` |
| `time`, in `us` | `time` |
| `time`, in `ns` | Not projectable |
| `timestamp`, not zoned, in `ms` or `us` | `timestamp` |
| `timestamp`, zoned, in `ms` or `us` | `timestamptz` |
| `timestamp`, not zoned, in `ns` | `timestamp_ns`, in format version 3 |
| `timestamp`, zoned, in `ns` | `timestamptz_ns`, in format version 3 |
| `string` | `string` |
| `binary` | `binary` |
| `list`, `struct`, `map` | `list`, `struct`, `map` of the mapped types; a list's `size` is not projected |
| `"null"` | Not projectable |

Whether or not a dataset is projected, the Parquet implementation stores every column in the Parquet type that the Iceberg specification gives for its Iceberg type: integers of 8 and 16 bits, signed or unsigned, as 32-bit integers; unsigned 32-bit integers as 64-bit integers; unsigned 64-bit integers as decimals of 20 digits; timestamps in milliseconds in microseconds; and lists with a `size` as lists, the size being restored from the contract when they are read. Every column and nested field is stored as optional, whatever the contract declares, except the keys of maps, and carries the field ID its dataset assigns it; the runtime's checks enforce a declared absence of nulls ([D96](../architecture/decisions/0096-describing-data-and-observing-contracts.md)). Every file the Parquet implementation writes also carries its contract in its footer, under a key of the platform's. Reading casts the stored types back to the contract's types ([D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md)). A column that is not projectable is reported by the projection, and its owner may declare the column with another type, to which reading converts it, or opt the dataset out.

A projected table evolves under Iceberg's own rules. Its columns and nested fields are optional, except the keys of maps, as the files store them, so that a change of nullability never changes the table. A change that Iceberg refuses, such as a change of type, drops the column and adds one of the same name under a new field ID, once every partition of the current version has been written under the new contract; until then the table stays at the last version it could project.

### Changes to tabular contracts

Under the annotations of its schema, an added column or struct field is an addition, bridged by nulls only where it is nullable, and a removed one a removal; columns in another order are a reordering; an integer widened to one that holds all its values, a `float32` widened to a `float64`, or a decimal widened to a greater precision with the same scale is a widening; a column becoming nullable is a loosening; and any other change of type, unit, size or zoning is a change to a field that must not change. A slice whose partitions were written under different contracts is read under the newest, bridging additions, removals, widenings and loosenings, and converting to the types a declared contract states ([D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md), [D97](../architecture/decisions/0097-reading-through-open.md)).
