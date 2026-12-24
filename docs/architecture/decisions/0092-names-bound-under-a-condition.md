# 92. Names bound under a condition

Date: 2026-12-24
Applies to: platform.controlPlane, platform.unitRuntime, platform.derivationUnit

## Status

Accepted

Amends [66. Python node interface](0066-python-node-interface.md)

## Context

[D66](0066-python-node-interface.md) has the reader resolve the names of decorators and annotations through the module's imports, imports made only for type checking included, and does not say what an import under any other condition means. The reader never runs the code ([D68](0068-single-reader-of-python-node-code.md)), so it cannot know which branch of a condition applies. Left open, the question has three bad answers: a name imported under a condition is reported as not imported; a name also imported outside the condition is taken from there without a word; and a function whose `node` is imported in a `try` is read as no node, so that it disappears without an error.

## Decision

What a reader of Python node code makes of a name that the module binds under a condition.

- **Type checking.** The body of `if TYPE_CHECKING:` at module level counts as the module's own, and its `else` is ignored, as type checkers read both.
- **Other conditions.** A name that the module binds in any other statement that may not run or may run in part, such as another `if`, a `try`, a `with` or a loop, is never followed. Using it in a decorator, an annotation or a default of a node, or in a type alias or an output class that a node uses, is an error, also when the module binds it outside the condition as well.
- **Nodes never disappear.** A function decorated with a name that stands for `node` in any of its bindings under a condition is reported, never read as a function that is no node.
- **Defaults.** A default uses a name only where it builds a duration or a date from literals, and the reader follows that name to compute the value.
- **Wildcard imports.** A wildcard import is an error under a condition too, since it hides which names it binds, `node` among them.
- **Other names.** A name that none of these use may be bound in any way, and a function that is no node may use it anywhere, since the platform never reads that function.
- **Error.** The error has a code of its own, since the name is not missing.
- **Amends.** [D66](0066-python-node-interface.md): which bindings of a module the reader follows.

## Consequences

- An author moves the import of a type or of `node` out of its condition. These names come from Python's standard library, the SDK, Ibis, Polars and the code's own root, which rarely depend on one.
- Optional libraries that a node's code uses, imported in a `try`, need no change.

## Rejected alternatives

- Evaluating known conditions, such as the version of Python, as type checkers do. A type checker is told the version; the reader does not know the version in the image that will run the node, and a `try` has no value to evaluate.
- Following a name whose branches all bind it to the same thing. The author can write that binding once without the condition, and the reader would analyze every branch.
- Following the first branch. It is a guess, and a wrong one gives a wrong contract without an error.
- The existing code for a name that is not imported. It sends the author to look for a missing import that is there.
