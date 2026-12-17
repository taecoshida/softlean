# Finite separating-probe certificate

This AI-assisted example demonstrates SoftLean's finite checking interface on a small synthetic set-cover problem. It is not a new theorem, an enumeration of arbitrary collisions, or a proof of the general cyclic-probe result.

Three pairs of length-six binary cyclic words:

| Pair ID | First word | Second word |
|---|---|---|
| 0 | 000111 | 001011 |
| 1 | 000111 | 001101 |
| 2 | 001011 | 001101 |

A probe with three distinct lags counts the positions at which all three shifted bits are 1. A support is the set of pair IDs whose counts differ. The supplied nonempty support list is `[[0,1],[1,2],[0,2]]`. For these words, the supports of probes (0,1,2) and (0,1,3) cover all three pairs.

From the repository root, run:

```sh
python softlean.py examples/circulation_cyclic_certificate.json --out circulation_verification.json
```

No plugin, network service or optional dependency is needed. Expected results with the SoftLean 1.2a core:

| Claim | Expected result | Cases |
|---|---|---:|
| circulation.no_single_support | FINITE_PASS | 3 |
| circulation.two_supports_cover | FINITE_PASS | 1 |
| circulation.false_single_control | COUNTEREXAMPLE | 1 |

The final claim is intentionally false and demonstrates the counterexample output, not a regression failure. The certificate only checks the **supplied support list**; it does not itself enumerate all legal probes or establish the completeness of that list. The example has no relation to a published collision dataset. The three words and the certificate are synthetic demonstration inputs.

The broader source of motivation is the public, unreviewed [cyclic-probe research note](https://github.com/taecoshida/cyclic-probe-optimization/blob/a505f6a2c10c8c1eaa855ef50ffbd69b9c49db16/README.md). This example does not copy the note's source code, formal proofs or externally sourced collision data. Prepared with AI assistance for Tae Coshida's SoftLean project.
