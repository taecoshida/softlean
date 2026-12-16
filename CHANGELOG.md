# 1.2a

- Distinguish claim errors, undefined operations and resource limits from counterexamples; independent claims continue.
- Reject negative, Boolean and out-of-bounds sequence indices.
- Validate claim fields, binders, operators, arities and referenced definitions; reject object expressions in literal arrays.
- Short-circuit Boolean branches while structurally validating dead branches.
- Separate Boolean from numeric equality, including nested arrays.
- Reject empty verification workspaces; distinguish snapshot match from completed verification.
- Preserve package format /1 and exact kernel hash compatibility.

These changes affect semantics; original v1.1 is required for exact historical replay. Migrate old modules explicitly rather than relabeling kernel hashes. See SPEC.md and VALIDATION.md for limitations.
