# SoftLean 1.2a language and transfer specification

## JSON module
A module has optional `definitions` and `claims` objects, mapping globally unique
names to objects. Definitions contain `params` (list of parameter names) and
`body` (expression). Claims contain `forall` (ordered list of [name, domain
expression] pairs), optional `assume` (Boolean expression, default true),
`assert` (Boolean expression), optional `argument` (stored text), and optional
`depends` (claim IDs). Each later domain may reference earlier bound variables.
Dependencies are verification gates, not inference rules. Avoid cycles.

Expressions: non-object JSON values are literals. Arrays are literal, not
recursively evaluated; objects inside literal arrays are rejected at claim validation.
Use the explicit `list` operator to construct arrays from expressions. `{"var":"x"}` references a bound variable;
`{"call":"definition.name","args":[...]}` calls a definition;
`{"op":"add","args":[...]}` applies an operator to evaluated arguments.
Operations are eager except `and`, `or`, `implies`, and `if`, which short-circuit.
`if(condition, then, else)` evaluates only the selected branch. Boolean operators
require Boolean values for evaluated operands. All branches are structurally
validated before evaluation, including unreachable branches. No arbitrary Python eval in JSON.
Objects are reserved for expressions, not general literal maps.

Example module:
```json
{"claims":{"demo.nonnegative":{"forall":[["x",[0,1,2]]],"assert":{"op":"le","args":[0,{"var":"x"}]},"argument":"Direct finite enumeration."}}}
```

Built-ins: powerset(list), product(lists...), range(Python range arguments),
len(x), eq(a,b), le(a,b), add(numbers...), not(x), and(values...), or(values...),
implies(a,b), if(condition,then,else), list(values...),
subset(a,b), union(a,b), intersection(a,b), get(sequence,index),
closure(seed,rules) where each rule is [inputs, output] and facts are hashable,
fiber(sequence,value), iterate(mapping,start,nonnegative_count).
`get` requires a nonnegative, in-bounds integer index (Boolean indices rejected);
`iterate` checks each index and rejects negative counts. `eq` distinguishes Boolean
from numeric values, including in nested arrays, and `fiber` uses this equality.
Use homogeneous comparable values for sorted set operations; these still use
Python set semantics. No general static typing.
Claim validation checks permitted fields, ordered binder names, known operators,
built-in arities and referenced definitions. Each evaluated quantifier domain must
be a list. Extension arities and arbitrary Python behavior remain runtime concerns.

Extensions: a trusted self-contained Python module exports `OPERATORS`, a dict
from unique `ext.namespace.name` strings to deterministic callables. Operators
receive evaluated arguments. Example `OPERATORS={'ext.demo.max':max}`.
Plugin names must not collide. Keep results compatible with the consuming
operators; use JSON-compatible values for quantified domains and witnesses.

Results: FINITE_PASS, COUNTEREXAMPLE, VACUOUS, BLOCKED, UNDEFINED, ERROR, LIMIT.
UNDEFINED denotes explicitly detected out-of-domain operations; ERROR denotes
malformed expressions or other evaluation failures; LIMIT denotes the case cap.
These are not mathematical counterexamples. Claim-level errors include phase,
assignment, type, and message; independent claims continue. Cases count applicable
assignments attempted (including the first counterexample or evaluation failure).
The case limit is one million applicable assignments; it is not a time or memory limit. The engine stops at
that counterexample. Formal proof and empirical status are NOT_CHECKED.
The fingerprint tracks core source, referenced definitions, claim, directly
used plugin files and dependency claims, not arbitrary runtime dependencies.
Do not use cached results from another source as evidence. Package replay is fresh.

## Package format softlean-package/1
ZIP containing manifest.json and the exact members declared by its `files` map.
Manifest fields: `format`, `kernel_sha256` (SHA-256 of softlean.py bytes),
`files` (relative path -> SHA-256 of raw bytes). Permitted paths:
- modules/<ASCII letters/digits/_/->.json (at least one)
- history/<module>/<64 lower-case hex characters>.json
- plugins/<ASCII letters/digits/_/->.py
- verification.json (optional historical snapshot)

No extra paths, duplicate names or directory entries. Uncompressed archive
limit 32 MiB, 10,000 entries. The manifest is not signed; a sender can alter
both a payload and its hash. The receiver should use a known trusted core.
Restore copies exact validated member bytes into a new directory; it does not
execute code. Replay requires matching kernel hash and explicit permission for
plugins, recomputes all claims, and compares statuses/cases/witnesses with the
snapshot. A package with no snapshot reports matches_snapshot=null. Replay also
reports verification_complete=false and nonzero exit status if claim evaluation
failed, even when the historical snapshot matches.

Package generation does not validate whether all external dependencies are
present; a fresh replay is the acceptance criterion. Use self-contained plugins.
