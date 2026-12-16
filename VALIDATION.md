# Validation

Private pre-publication testing, 2026-12-17.

- Python 3.11.9 and 3.12.10 on Windows: 40/40 test checks passed on each runtime.
- All 21 bundled sample outcomes reproduced on both runtimes: 14 FINITE_PASS, 7 intentional COUNTEREXAMPLE, 20,029 applicable cases (20,015 in passing claims), matching snapshots and completed verification.
- The sample ZIP was rebuilt from source and replayed without copied snapshots.
- Older v1.1 archives were also tested against their original kernel: all 11 selected packages agreed with their stored snapshots, covering 395 historical claim records including repetitions and 12,150,515 applicable enumerated cases. This is historical replay, not 395 independent mathematical discoveries, and does not establish general correctness of v1.2a.
- In a separate v1.2a compatibility check, 9 of 11 plugin-free external packages matched directly, one required an explicit migration because of intentional semantic strictness, and one did not complete within the tested time budget. 14 external-plugin packages were not executed in that v1.2a check. The external archives, plugins, migration and detailed results are not included here.

These results support reproducibility of the tested finite workloads only. They are not independent peer review, proof of all encoded propositions, a security audit, a novelty assessment or a universal benchmark. The sample workload and source-specific checks are available here; historical archive aggregates cannot be reconstructed from this package alone.
