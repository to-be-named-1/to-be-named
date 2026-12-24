# 93. Dates and durations in defaults

Date: 2026-12-24
Applies to: platform.controlPlane, platform.unitRuntime, platform.derivationUnit

## Status

Accepted

Amends [66. Python node interface](0066-python-node-interface.md)

## Context

[D66](0066-python-node-interface.md) has the default of a duration or a date built from literals, as in `timedelta(minutes=90)`, and gives a date-time no default. It does not say what holds inside a list or a mapping, such as a list of waiting times between attempts. Read as a literal, `["PT90M"]` satisfies the schema of a list of durations, but it is a list of strings: a type checker refuses it for a `Sequence[timedelta]`, and a direct call of the function, as in its author's tests, passes strings where the platform passes durations.

## Decision

How node code writes the dates, durations and date-times of a parameter's default.

- **One rule at any depth.** A date or a duration is built from literals wherever it stands in a default, alone or in a list or a mapping: `[timedelta(minutes=90)]`, `{"first": date(2026, 1, 31)}`. Its text is refused in every place.
- **Written out.** The list or mapping that holds them is written out in the default, without unpacking another, and a mapping's keys are literals.
- **Date-times.** A date-time has no default in any place, so that a list or a mapping of them may only be empty by default.
- **Amends.** [D66](0066-python-node-interface.md): the defaults of lists and mappings.

## Consequences

- A default has the type of its annotation, for a type checker and for a direct call.
- A wrong date or duration in a default cannot be built, so a reader of node code writes the text of durations and never reads it.

## Rejected alternatives

- Text in lists and mappings. Type checkers refuse it, a direct call receives strings, and an item would follow the opposite rule of a single value.
- Both forms. One thing would be written in two ways, one of them wrong as Python.
- Date-times built from literals. They need a rule for time zones, and a single date-time has no default either.
