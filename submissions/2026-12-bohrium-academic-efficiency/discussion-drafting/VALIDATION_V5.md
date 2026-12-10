# VALIDATION v5

Environment: WSL2 Ubuntu 24.04, Python 3.12.3. All material is local and
synthetic; no official fixed case was available or run.

## Package

17 text files, 96,567 bytes, `package-check` errors=0. The 22 macOS AppleDouble
sidecars carried in by the migration were removed from the submission directory
before packaging.

## Decision corpus (the variable under test)

`work/v5-tests/run_decision_corpus.py` → `PASS`

| Assertion | Result |
|---|---|
| Necessary qualifiers kept | 6/6 |
| Redundant defensive wording revised | 8/8 |
| Plain statements falsely flagged | 0 |
| v3 first-match under-detection | same paragraph, two identical generic limitations: v3 = 1 finding, v5 = 2 |
| Repeated sentence | `review`, not a deletion instruction |

The first run failed two cases (Chinese “本研究不声称…” was outside the pattern;
“复测” was not recognised as a specific next step). Both patterns were extended
and the suite re-run to a pass; the failure is recorded rather than hidden.

## Inherited suites

- `run_suite.py v5`: `PASS commands=13 assertions=6`, including byte-identical
  repeated `check` (`sha256=c4d66971…`), over-length exit 2, malformed JSON
  exit 2 and fabricated-quote registration exit 2.
- `run_contract_ab.py v5`: `PASS commands=15 assertions=3`; with the external
  common contract v1=`partial`, v5=`success`, discussion and evidence identical;
  with both contract sources missing, `partial` plus the explicit warning.

## Not verified

No official fixed cases, no baseline-agent comparison, no DeepSeek Harness run.
The decision table reasons from surface evidence and can over-`keep`; that
direction only withholds deletions and does not delete a sourced boundary.
