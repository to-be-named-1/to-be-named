# 98. Roles and item forms of format types

Date: 2026-12-25
Applies to: platform.controlPlane, platform.unitRuntime

## Status

Partial

Amends [17. Dataset families and first-release scope](0017-dataset-families-and-first-release-scope.md)
Amends [18. Format types, plugin implementations and bindings](0018-format-types-plugin-implementations-and-bindings.md)
Amends [69. Format types and their implementations](0069-format-types-and-their-implementations.md)

## Context

[D69](0069-format-types-and-their-implementations.md) has a format type declare the roles that the files of its items play, each with a kind (primary, index or sidecar), whether it is required and how many files fill it, and list its item forms by name; an implementation maps filename patterns onto the type's roles and may add roles of its own. Nothing in the record behaves by a role's kind. A type's roles describe one encoding of its items, while its item forms are what node code may receive whatever encoding a dataset is stored in ([D80](0080-forms-of-node-code.md)), so the files a form gives belong to the form. The status is Partial: the field by which an implementation names its native item form is open.

## Decision

Where roles are declared, and what an item form and an implementation state about the files of an item.

- **Item forms hold their files.** A format type lists its item forms, each with the files it gives, as roles with a name, whether each is required and how many files fill it, with an optional description for display. Its definition, which fixes everything its readers observe, is stated by the format type's specification and conformance suite, not by its document, which holds only what the control plane decides with ([D69](0069-format-types-and-their-implementations.md)). An item form is a promise of delivery: every dataset of the type can be handed to node code in it, as stored where the dataset's encoding is that form, and otherwise converted through the type's hub.
- **No roles on the type.** A format type declares no roles of its own besides those of its item forms, and a role has no kind.
- **Implementations declare their roles.** An implementation declares every role its stored files play, and names the item form its storage is, whose files it inherits; roles beyond them are its own, and no node can depend on them. Whether a dataset's files pass through as the form depends also on its settings, such as a delimiter.
- **Amends.** [D17](0017-dataset-families-and-first-release-scope.md), [D18](0018-format-types-plugin-implementations-and-bindings.md) and [D69](0069-format-types-and-their-implementations.md): roles are declared by item forms and by implementations, without kinds, and a type's item forms hold their files.

## Consequences

- What node code receives in an item form is stated once, by the form, whatever encoding stores a dataset.
- An implementation is described like a subclass of its type: it states what is specific to its encoding and inherits what is general.

## Rejected alternatives

- Roles with kinds on the type. Nothing behaves by a kind, and roles of one encoding would describe forms of every encoding.
- Implementations limited to the type's roles plus roles of their own. The roles of the files an implementation stores would be declared in two places.

## Follow-ups

- The field by which an implementation names its native item form, a single name or entries that depend on its settings.
