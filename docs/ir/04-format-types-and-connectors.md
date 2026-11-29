# Format types and connectors

What the documents of format types, format implementations and connectors declare, how a format type's contracts are classified and identified, and the tabular format type as a worked example ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md), [D70](../architecture/decisions/0070-connectors-and-storage-kinds.md), [D72](../architecture/decisions/0072-contracts-probes-and-drift.md), [D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md)).

## Plugin documents

A document of kind `format_type` describes one version of a format type, one of kind `format_implementation` one version of an implementation of a format type, and one of kind `connector` one version of a connector. Projects do not commit them, and the rule of locations does not apply to them ([Documents](01-documents.md)).

The SDK generates the documents of implementations and connectors from literal attributes of their classes, and CI generates them again and fails where one differs from the document committed. The control plane reads the documents and never the classes ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md)).

- `name` is an identifier ([Documents](01-documents.md)), such as `tabular` or `bam`. Names qualified by a publisher are left to plugin identity ([D56](../architecture/decisions/0056-ir-documents-and-identifiers.md)).
- `version` is an integer of at least 1. A document refers to a format type as `name@version`, such as `tabular@1`.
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
roles:
  alignment: { kind: primary, required: true, count: one }
  index:     { kind: index, required: false, count: one }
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
| `roles` | The roles that the physical files of an item play, keyed by role name: each with its `kind`, `primary`, `index` or `sidecar`; whether it is `required`; and its `count`, `one` or `many` files. Roles apply to data stored as files |
| `links` | Relations between items of one dataset, such as the two reads of a pair, keyed by link name: each with its `count`, `one` or `many` items, and whether it is `required`. Absent where the type links no items |
| `contract` | The contract schema: a JSON Schema 2020-12 that every contract of the type satisfies, with the annotations below |
| `size_measures` | The measures, besides bytes, that implementations report for each artifact and partition, keyed by name. Bytes are always reported and never listed |
| `hub` | The in-memory representation through which the type's richer forms convert and that nodes sharing a unit hand on: `arrow`. Absent for a type that offers only item forms |
| `previews` | The kinds of structured data that `preview` returns for the type, from the platform's vocabulary: `table`, rows of named columns |

Every format type stored as files has the item form, an item with one reference per role. A type with a `hub` may offer richer forms, which convert through it. An item form fixes its encoding, such as Parquet for tables ([D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md)): where the stored encoding differs, the runtime converts through the hub, and a type without a hub offers item forms in its own encodings only ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md)).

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

A change that consists only of additions of items the older data may lack, removals, widenings, loosenings and reorderings can be bridged by reading the older data under the newer contract; the platform enforces no compatibility rule of its own ([D72](../architecture/decisions/0072-contracts-probes-and-drift.md)).

## Format-implementation documents

```yaml
ir_version: 0
kind: format_implementation
name: bam
version: 1
title: BAM
implements: bam@1
image: platform-base
entry_point: families.genomics.bam:Bam
capabilities: [validate, metadata, preview, splits]
storage_kinds: [s3, gcs, azure_blob, filesystem]
patterns:
  alignment: "{item}.bam"
  index: ["{item}.bam.bai", "{item}.bai"]
```

| Field | Meaning |
|---|---|
| `implements` | The format type and version it implements, as `name@version` |
| `image` | `platform-base` or an image digest |
| `entry_point` | Its class, written `module:Class` |
| `capabilities` | The functions it provides: `validate` and `metadata`, which are REQUIRED, and any of `open`, `encode`, `preview`, `profile`, `compare`, `canonicalize` and `splits` |
| `storage_kinds` | The storage kinds in which it represents data ([D70](../architecture/decisions/0070-connectors-and-storage-kinds.md)) |
| `patterns` | For each role of the type that its files fill, a pattern or a list of patterns |
| `roles` | Roles of its own, declared as in a format-type document, on which no node can depend; their patterns are in `patterns` |
| `settings` | The settings it takes, keyed by name, as parameter schemas without the formats `column`, `column_selector`, `binding` and `secret` ([Node types](03-node-types.md)) |
| `in_place` | The encoding in which engines read its data in place, from the SDK's vocabulary of encodings: `parquet`, `iceberg`, `delta` or `postgres` |
| `engine_write` | The encoding that engines write for it, from the same vocabulary |

A pattern is a path relative to a partition's location, in which `{item}` stands for the item key and appears exactly once; `*` matches any characters within one path segment. The key is the part that `{item}` matched, a file's stem or a directory's name, and the files whose patterns match with the same key form one item ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md)). A dataset's declaration MAY override an implementation's patterns.

Without `open`, the runtime reads the item form from the roles of the items that the manifest or, for external data, discovery lists, and engines read the data in place where `in_place` names an encoding they read; with `open`, the implementation can also deliver it. Without `encode` or `engine_write`, outputs arrive as item forms in the implementation's own encoding, and an output in a richer form can be bound only to a dataset whose implementation has one of them ([D69](../architecture/decisions/0069-format-types-and-their-implementations.md)).

A reader MUST reject an implementation whose `patterns` name a role neither its type nor its `roles` declare, or omit a required role, and one whose `settings` break the profile of parameter schemas.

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
    address:
      type: object
      required: [bucket, key]
      additionalProperties: false
      properties:
        bucket: { type: string }
        key: { type: string }
    pinning: object_version
    narrowing: [session_policy]
    in_place: [duckdb, polars]
    create_only: true
  filesystem:
    address:
      type: object
      required: [root, path]
      additionalProperties: false
      properties:
        root: { type: string }
        path: { type: string }
    pinning: modified_size
    narrowing: [mount]
    in_place: [duckdb, polars]
    create_only: true
connection:
  endpoint: { type: string, default: "" }
  region: { type: string, default: "" }
```

| Field | Meaning |
|---|---|
| `capabilities` | Its primitives, any of `list`, `read`, `write` and `engine_config`; and its source and target operations, any of `discover`, `probe`, `commit_target` and `produce` |
| `storage_kinds` | The storage kinds it serves, keyed by name, each declared as below |
| `connection` | The settings of a connection, keyed by name, as parameter schemas without the formats `column`, `column_selector` and `binding` ([Node types](03-node-types.md)); a setting of format `secret` is supplied by a secret provider ([D70](../architecture/decisions/0070-connectors-and-storage-kinds.md)) |
| `produces` | With `produce`, the format type, as `name@version`, of data that has no stored representation, which the connector delivers and whose contract it states |

Each storage kind declares:

| Field | Meaning |
|---|---|
| `address` | The JSON Schema of an address of that kind. Keys within an address are paths, written with `/` |
| `pinning` | How firmly a position pins what the storage holds: `object_version`, `entity_tag`, `modified_size`, `snapshot` or `none` |
| `narrowing` | How access is narrowed to a scope's paths: tokens, any of `session_policy`, `access_boundary` and `signature`, or `mount`. Empty for a kind that serves only as an external source read through a connection |
| `in_place` | The engines that read data on it in place: any of `duckdb` and `polars` |
| `create_only` | Whether it refuses on request to overwrite an object |

Storage kinds are named by identifiers, and connectors that serve the same storage kind MUST declare it alike; a reader MUST reject a connector whose declaration of a storage kind differs from one already registered. A location is a storage kind and an address of that kind ([D70](../architecture/decisions/0070-connectors-and-storage-kinds.md)).

## The tabular format type

`tabular@1` is the format type of tables ([D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md)).

```yaml
ir_version: 0
kind: format_type
name: tabular
version: 1
title: Tables
description: Rows of named, typed columns.
roles:
  data: { kind: primary, required: true, count: one }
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
              unit: { enum: [s, ms, us, ns] }
              zoned: { type: boolean }
        - if: { required: [type], properties: { type: { const: list } } }
          then:
            required: [items]
            properties:
              items: { $ref: "#/$defs/element" }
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

A contract of `tabular@1` is a schema: its columns, each with a name, a type and whether it may hold nulls, a column being nullable unless it states otherwise. Its types are logical: a contract never states a physical encoding, such as a large, view or dictionary variant, and never a writer's metadata. `"null"` is written quoted, since an unquoted `null` is YAML's null.

- `int8` to `uint64` are signed and unsigned integers of 8 to 64 bits, and `float32` and `float64` floats.
- `decimal` holds up to 38 digits, of which `scale`, no greater than `precision`, follow the point.
- `time` is a time of day in microseconds.
- `timestamp` is in seconds, milliseconds, microseconds or nanoseconds. A zoned timestamp is an instant: the contract records that it is zoned but never its zone, so that the same instants written in different session zones have one contract.
- `list`, `struct` and `map` nest these types. The keys of a map hold no nulls.

Column order is kept for display and positional outputs, while the canonical form sorts columns and struct fields by name. Every item is one data file, and rows are its size measure. A column's name or a struct field's name is unique among its siblings.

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
| `time` | `time` |
| `timestamp`, not zoned, in `s`, `ms` or `us` | `timestamp` |
| `timestamp`, zoned, in `s`, `ms` or `us` | `timestamptz` |
| `timestamp`, not zoned, in `ns` | `timestamp_ns`, in format version 3 |
| `timestamp`, zoned, in `ns` | `timestamptz_ns`, in format version 3 |
| `string` | `string` |
| `binary` | `binary` |
| `list`, `struct`, `map` | `list`, `struct`, `map` of the mapped types |
| `"null"` | Not projectable |

In a projected dataset, every column is stored in the Parquet type that the Iceberg specification gives for its Iceberg type: integers of 8 and 16 bits, signed or unsigned, as 32-bit integers; unsigned 32-bit integers as 64-bit integers; unsigned 64-bit integers as decimals; and timestamps in seconds and milliseconds in microseconds. Reading casts them back to the contract's types ([D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md)). A column that is not projectable is reported by the projection, and its owner may declare a cast or opt the dataset out.

### Changes to tabular contracts

Under the annotations of its schema, an added column or struct field is an addition, bridged by nulls only where it is nullable, and a removed one a removal; columns in another order are a reordering; an integer widened to one that holds all its values, a `float32` widened to a `float64`, or a decimal widened to a greater precision with the same scale is a widening; a column becoming nullable is a loosening; and any other change of type, unit or zoning is a change to a field that must not change. A slice whose partitions were written under different contracts is read under the newest, bridging additions, removals, widenings and loosenings ([D74](../architecture/decisions/0074-reading-and-writing-tabular-data.md)).
