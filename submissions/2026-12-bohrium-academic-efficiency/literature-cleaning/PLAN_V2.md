# PLAN v2 — remove prepared answers and formal test outputs

Baseline: v1 (`outputs/submission`, attempts 152496 and 154301). Both attempts
reached the standalone ingress (`canonical_path=/app/submission`, `copied=true`)
and then failed with `Standalone evaluation failed: JudgeUnavailable`; neither
received a score.

## Contract violation found in v1

The task statement explicitly says: "Do not submit prepared answers or formal
test outputs." v1 nevertheless shipped `examples/synthetic_output/` containing
six generated result files, including a 337,391-byte `result.json`. This is both
a direct contract violation and a concrete local factor that can be removed
before blaming the judge service.

## Single variable

Delete the six prepared outputs and all references to them. Examples retain only
the synthetic input, rules and invocation; results are generated at runtime.
The cleaner, tests and scientific behaviour are unchanged. Version metadata and
the immutable-tag URL move to 2.0.0.

## Verification

Run the unchanged tests, scan every package reference, and audit the final file
set. This cannot prove that JudgeUnavailable is resolved; it only removes the
identified violation and retries with a contract-conforming package.

## Stop rule

If the same JudgeUnavailable occurs on this clean package, stop retrying the
same route and report challenge ID plus all three attempt IDs to the organisers.
Do not spend further attempts on content changes without a scoring signal.
