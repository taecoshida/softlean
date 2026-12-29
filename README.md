# SoftLean 1.2a

**Portable finite mathematical verification for collaborative research.**

SoftLean represents definitions, assumptions, claims, finite domains, arguments and revisions as structured data. It enumerates a declared finite domain, finds counterexamples and packages claims with their verification history so another researcher can reproduce or revise them.

SoftLean is a research prototype, not a formal proof assistant. It is an independent project and is not affiliated with Lean or mathlib. A finite pass is not a proof of an unrestricted mathematical statement.

## Quick start

Python 3.11 or 3.12; standard library only. Run in the project directory:

```sh
python demo.py
python package.py inspect examples.sl.zip
python package.py verify examples.sl.zip --trust-plugins
python test_package.py
python test_v12a.py
```

On Windows, `py -3` may be used instead of `python`. No pip installation or internet connection is necessary. The demo generates (and overwrites) a local example ZIP; it is not stored in source control.

**Plugin warning:** the bundled demonstration runs local Python plugins. Inspect the source before executing it. The trust flag permits arbitrary Python execution; this tool does not sandbox plugins. Do not execute untrusted code in a normal work environment.

Expected: 21 example claims, 14 finite passes and 7 intentional counterexamples; 20,015 applicable cases in passing claims, 20,029 applicable cases in total including the first counterexample in each failing claim. Snapshot agreement should be true. The two test scripts together contain 40 passing checks.

## Minimal claim

Save the following as a JSON module:

```json
{
  "claims": {
    "demo.nonnegative": {
      "forall": [["x", [0, 1, 2]]],
      "assert": {"op": "le", "args": [0, {"var": "x"}]},
      "argument": "Direct finite enumeration."
    }
  }
}
```

This checks only the specified values of x. The argument text is recorded, not proved.

## Create, share and revise

```sh
python workspace.py --workspace mymath import time examples/time.json
python workspace.py --workspace mymath verify --plugin plugins/demo.py
python workspace.py --workspace mymath inspect time.all_parallel_saves
python package.py pack mymath mymath.sl.zip --plugin plugins/demo.py
```

Send the package to a recipient with the identical kernel. The package contains the mathematical modules, revision history, supplied plugins and optional historical outcomes; it does not include the interpreter. Plugins must be self-contained or have their dependencies separately provided.

```sh
python package.py inspect mymath.sl.zip
python package.py verify mymath.sl.zip --trust-plugins
python package.py restore mymath.sl.zip received
```

Edit a copy of `received/modules/time.json` as `time_revision.json`, then:

```sh
python workspace.py --workspace received revise time time_revision.json
python workspace.py --workspace received verify --plugin received/plugins/demo.py
python package.py pack received revised.sl.zip --plugin received/plugins/demo.py
```

Inspection checks archive names and integrity without executing plugins. A matching hash does not authenticate the sender. Replay performs fresh verification, independently of stored results. Restore refuses an existing destination.

## Interpreting a result

| Status | Meaning |
| --- | --- |
| FINITE_PASS | All applicable assignments in the declared finite domain passed. |
| COUNTEREXAMPLE | The checker found a failing applicable assignment. |
| VACUOUS | No assignment satisfied the assumptions. |
| BLOCKED | A required claim did not pass. |
| UNDEFINED / ERROR / LIMIT | Evaluation did not establish a mathematical result. |

`matches_snapshot=true` indicates reproducibility of recorded outcomes, not proof of mathematical truth. Exit code 0 indicates completed replay, which may include counterexamples; 1 indicates errors or incomplete verification; 2 indicates a completed replay differing from the snapshot. Formal proof and empirical validity are NOT_CHECKED.

## Documentation and scope

- SPEC.md — language, operators and package format.
- HANDOFF.md — independent reproducibility workflow.
- CHANGELOG.md — compatibility and changes.
- VALIDATION.md — tested behavior and limitations.

The core uses exact source hashes for package compatibility. Old packages remain bound to their original kernel. Do not substitute a newer hash to bypass this rule.

Limitations include absence of general static typing, theorem proving, proof-kernel guarantees, cryptographic sender authentication, sandboxing, comprehensive CPU/memory limits, automatic dependency packaging and merge support. Passing a bounded model does not demonstrate real-world validity. Some set operations retain Python's set semantics. The enumeration stops at the first counterexample. All bundled examples are synthetic demonstrations, not observations.

## Related tools

[Blind Review Kit](https://taecoshida.gumroad.com/l/blind-review-kit?utm_source=github&utm_medium=referral&utm_campaign=blind-review-launch) is a separate paid tool from MDG Market. Record your own assessment offline before reading an AI answer, then compare the two and export a report. SoftLean remains free to use under the MIT license.

[独立盲検監査キット（日本語版）](https://taecoshida.gumroad.com/l/blind-review-kit-ja?utm_source=github&utm_medium=referral&utm_campaign=blind-review-ja-launch) は、MDG Marketの有料ツールです。AIの回答を見る前に自分の判断を記録し、照合結果を報告書にまとめられます。日本語の解説付き演習を4問収録しています。

## License and project origin

SoftLean is an AI-assisted research prototype initiated by Tae Coshida. The source and bundled synthetic examples in this repository are released under the [MIT License](LICENSE). Feedback, counterexamples and independent reproducibility reports are welcome.
