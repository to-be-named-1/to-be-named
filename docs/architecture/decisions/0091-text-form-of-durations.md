# 91. Text form of durations

Date: 2026-12-24
Applies to: platform.webApp, platform.controlPlane, platform.unitRuntime, platform.derivationUnit

## Status

Accepted

Amends [57. Node-type contract](0057-node-type-contract.md)

## Context

[D57](0057-node-type-contract.md) types a duration as a string with the format `duration`, the counterpart of CEL's `duration`, and says nothing of the text. JSON Schema takes the format from RFC 3339, whose grammar has whole seconds only and has months and years, whose length varies. Python's `timedelta` holds microseconds, so a default such as 3.5 seconds has no text under that grammar. CEL reads neither: it writes 3.5 seconds as `3.5s`, so the control plane converts whatever the text is. cel-go holds a duration in 64 bits of nanoseconds, a little over 106,751 days.

Validators disagree: of three libraries, those for Go and JavaScript refuse fractions of a second and accept months, and the one for Python accepts both and exponents as well. The libraries for Go and JavaScript let the rule be replaced; with one shared pattern in its place both gave the right answer on each of 22 strings, as Python's own pattern matching did.

## Decision

How a duration is written wherever the parameter profile is used: parameters, value outputs, and the settings of implementations and connections.

- **Form.** A duration is `P`, then days, hours, minutes and seconds in this order, each optional and at least one present, with `T` before the first of hours, minutes and seconds: `P7DT12H`, `PT90M`, `PT3.5S`. Seconds may have a fraction of up to six digits, so that every `timedelta` has an exact text. There are no weeks, months, years, exponents or signs. A day is 24 hours.
- **Amounts.** Any amounts are accepted, so that a person may write `PT90M`. Durations are equal when their lengths are equal, however they are written. The platform's own tools write one text for each length: hours below 24, minutes and seconds below 60, parts that are zero left out, and `PT0S` for none.
- **Range.** A duration is not negative and at most 106,751 days, so that CEL holds every one of them.
- **Checking.** Each reader checks the text by this rule in place of the one that its JSON Schema library has for the format. The conformance corpus holds strings that every reader must accept and refuse.
- **Amends.** [D57](0057-node-type-contract.md): the text of the format `duration`, and its range.

## Consequences

- Every default that an author writes as a `timedelta` within the range reaches the node's code unchanged.
- A tool outside the platform that asserts JSON Schema's formats refuses fractions of a second.
- An expression whose result is negative, longer than the range or finer than a microsecond fails when the control plane evaluates it, before the unit starts.
- The web application, the control plane and the reader each hold the rule, and the corpus keeps them alike.

## Rejected alternatives

- Whole seconds only, as RFC 3339 has them. A default below a second would be an error for its author, and readers would still need a rule of their own to refuse months and years.
- CEL's own text, such as `5400s`. Only CEL reads it, and JSON Schema's format names another.
- A number of seconds. A schema could not tell it from any other number, and its unit would have to be known.
- One accepted text for each length. A person would convert 36 hours to `P1DT12H` for no gain, since values are compared by length.
- Negative durations. RFC 3339 has none, and no use of one in a node is known.
- No largest duration. A longer one would be accepted where it is written and fail only once an expression used it.
