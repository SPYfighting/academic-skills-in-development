# PLAN v5 — sentence-level defensive-expression decisions

Baseline: v3 (`discussion-drafting-v3.0.0`, attempt 153155 = 74.0/100). v4 (71.0)
is archived and contributes nothing to this version.

## Evidence boundary

Harbor returns one generic summary line for every attempt, so no rubric-level
signal exists. The only defensible input is the challenge statement's own
rubric and the direction of our score history: every added hard gate so far
failed to raise the score (v4 required-field gate −3.0, cleaning v2 strict
preflight −1.33, figure-series v2 completion gate −0.75), while additions that
complete delivery or verification gained slightly (v3 artifact manifest +1.33,
cleaning v3 audit +0.33, cleaning v4 exception contract +0.67, statistics v4
numeric QA +1.67).

## Single variable

`defensive_scan()` moves from paragraph level with a single first match per
pattern to sentence level with every match, and each finding carries a
`decision`:

- `revise` — redundant or unsupported wording (stacked hedges and stock
  signposts always; negative disclaimers and generic limitations when the
  sentence carries no sourced evidence).
- `keep` — the qualifier carries a sourced population, setting, design,
  comparison, numeric limit, or an authorized specific next step.
- `review` — repeated sentences; function-dependent.

Rationale: R1 (preventing redundant defensive expression) is worth 40 points and
R2 (necessary information and scientific boundaries) 30, and deleting a sourced
boundary caps R at 40 for that case. The model currently receives one
undifferentiated warning class, so it cannot tell which qualifier is protected.

## What must not change

No new blocking gate. Errors, status semantics, exit codes, word counting,
verbatim evidence binding, artifact manifest and source triage stay byte-equal
to v3 for the same input.

## Verification

`work/v5-tests/run_decision_corpus.py` measures the decision layer on 18
synthetic labelled sentences; `work/v2-tests/run_suite.py v5` and
`run_contract_ab.py v5` re-run the inherited suites unchanged.

## Rollback

Any inherited-suite regression, any change to the discussion body or evidence
for the same input, or corpus precision below 6/6 protected / 8/8 redundant
means v5 is not submitted. If the platform score is ≤ 74.0, v3 remains champion
and v5 is archived as an unsupported hypothesis.
