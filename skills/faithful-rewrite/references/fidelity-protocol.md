# Fidelity protocol

Use this reference when a target contains scientific content that could drift during rewriting. The goal is not to preserve every word; it is to preserve every proposition and its evidential status.

## 1. Build a protected-point inventory

Before editing, mark the source for:

- **Research state:** completed, observed, proposed, planned, expected, pending, untested, hypothetical or constructed.
- **Object and scope:** species, population, sample, site, instrument, manuscript, intervention or system being discussed.
- **Values and comparators:** numbers, units, ranges, thresholds, design values, baseline/null model and direction of comparison.
- **Terminology:** defined terms, abbreviations, names and codes that must remain exact.
- **Method and sequence:** step order, preconditions, gating logic, inclusion/exclusion rules and causal direction.
- **Evidence ownership:** which claim belongs to this study, a participant, a cited paper or a constructed example.
- **Logic:** shared premises, negation scope, concessions, exceptions and contrasting cases.
- **Claim strength:** descriptive, associative, causal, predictive, recommendatory or speculative.

Only points present in the source need a row. Do not manufacture a checklist item to reach a row count.

## 2. Choose the smallest sufficient edit

Prefer deletion, merging and re-ordering over adding new language. A good replacement usually:

- starts with the source's specific subject or finding;
- gives each distinct fact one clear location;
- uses concrete verbs already supported by the source;
- keeps conditions next to the claims they limit;
- retains citations on the same proposition;
- ends at the source's actual boundary.

If a paragraph is already clear, keep it. If it needs only a light edit, make only that edit.

## 3. Common drift traps

| Source feature | Unsafe rewrite | Safe handling |
|---|---|---|
| `拟验证` / `will test` | `验证了` / `validated` | Keep the future or proposed state. |
| Design value | Measured result | Keep `design value`, `target`, `pending freeze` or equivalent. |
| Constructed example | Study finding | Keep `constructed`, `illustrative` or `hypothetical`. |
| Participant says X | Interaction sequence shows X | Attribute the self-report to the participant. |
| Association | Causation | Keep `associated with`, `linked to` or the source's non-causal wording. |
| Null-model comparison | Universal rule | Keep the comparator and the limited inference. |
| Exception | General trend | Retain the exception and its scope. |
| Citation after a clause | Citation at paragraph end | Keep the citation on the same claim. |
| `only after X` | `after X` | Restore the gating condition. |
| Limited sample | All settings | Restore the actual sample or setting. |

## 4. Review the replacement against the source

Read the replacement without looking at the original, then read both side by side.

1. Can each replacement sentence be traced to a source proposition?
2. Did any plan, example, explanation or self-report become a result?
3. Did any comparison reverse direction or lose its comparator?
4. Did any hedge, negation, condition or exception weaken or disappear?
5. Did any citation move to a different claim?
6. Did any new number, unit, mechanism or software state appear?
7. Is the expression actually better, rather than merely shorter?

Record the answer in the fidelity rows. Use `needs author check` when the source does not support a safe decision.

## 5. Lexical checks are aids, not verdicts

The builder flags possible drift in numbers, citations, status terms and locked spans. A flag can be a false positive when a duplicate was intentionally removed or a term was replaced by an exact equivalent. Explain such cases in `review_note`; reserve `review_flag` for a real author check. A clean lexical report does not prove that evidence ownership or claim strength was preserved. Run the pattern sweep in `ai-patterns.md` after the semantic check, then recheck fidelity after any style edit.
