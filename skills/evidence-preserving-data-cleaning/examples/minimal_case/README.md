# Minimal synthetic case

This is an original synthetic published-aggregate-transcription-style example, not an official case, whiteboard, or prepared formal answer.

Injected examples include whitespace, a dictionary sentinel, an exact duplicate, a same-key conflict, an out-of-range value, an unknown unit, an invalid numeric, a true zero, an explicit unit conversion, and mojibake unit spelling. `data_dictionary.json` supplies semantics; `cleaning_workorder.json` is the reviewed executable plan.

Run from the Skill root:

```bash
python3 -B scripts/discover.py --input examples/minimal_case --work /tmp/evidence-cleaning-work
python3 -B scripts/clean.py --input examples/minimal_case --work /tmp/evidence-cleaning-work --output /tmp/evidence-cleaning-output --plan examples/minimal_case/cleaning_workorder.json
```

Expected local example observations:

- 11 input rows and 10 cleaned rows; the second identical `S-01` row is dropped.
- `S-02`, `S-03`, `S-05`, and `S-06` have blank cleaned values for different ledgered reasons; no value is imputed.
- `S-04` becomes `21.6 mg/dL`; `S-07` remains true zero; the `S-09` unit alias becomes `mg/dL` through the explicit mapping.
- Both conflicting `S-08` rows remain and require review.
- Four review groups, no missing output-contract fields, seven passing QA checks, and overall `partial` status because anomalies require human confirmation.
- `delivery_audit.json` additionally records all eight contract fields as resolved and all core/referenced artifacts as present with SHA-256 hashes. This record-only audit does not change `partial` status or QA.

The generated files belong in a temporary/work output directory, not in this static submission package.
