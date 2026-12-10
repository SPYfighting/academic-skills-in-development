# Defensive-expression review

The goal is calibrated directness, not maximum assertiveness and not a low count of negation words.

## Keep these when supported

- a design boundary that changes interpretation or applicability;
- the actual sample, setting, comparator or analysis population;
- a negative or null result relevant to the conclusion;
- a real exception or necessary condition;
- associative rather than causal wording for associative evidence;
- a specific unresolved issue that the case explicitly asks to present;
- faithful translation of a necessary qualification;
- an authorized, specific future recommendation.

State these calmly and usually once. A repeated boundary may be necessary when two different claims depend on it, but first check whether restructuring can avoid repetition without hiding scope.

## Prevent these during drafting

| Pattern | Revision move |
|---|---|
| “We do not claim that the sample represents every setting.” | State the sampled settings directly, using only supplied details. |
| “This preliminary study may potentially suggest…” | Use the evidence-calibrated verb and remove redundant modality. |
| “Although the study has limitations…” | Name the actual sourced boundary, or omit generic self-criticism. |
| “It should be noted that…” | Start with the substantive observation if the signpost adds nothing. |
| A possible confound listed only as an outline question | Do not name it as an established limitation; triage it as unverified. |
| “Further research is needed” without an authorized next step | Omit; if the outline supplies a next step, state that step specifically. |
| The same disclaimer after every finding | Keep the real boundary at the relevant interpretation and remove redundant repetitions. |

## Review by function

For each flagged phrase ask:

1. What scientific information does it carry?
2. Which supplied source supports that information?
3. Would deletion change correctness, scope, evidence ownership or reader use?
4. Is the same point already made for the same claim?
5. Can positive scope replace negative self-protection without adding a fact?

If the phrase carries a sourced constraint, keep or tighten it. If it only anticipates an imaginary objection, remove it. If the answer is unclear, record an uncertainty rather than guessing.

## Decision table used by the helper

Each flagged sentence receives one decision. The table shows what separates a
qualifier that must survive from one that should be rewritten.

| Code | `revise` when | `keep` when | Worked contrast |
|---|---|---|---|
| Stacked hedge | Always | — | Revise: “The effect may potentially reflect…” → “The effect was associated with…” (only if the association is what the records report). |
| Stock signpost | Always | — | Revise: “It should be noted that uptake rose 12%.” → “Uptake rose 12%.” |
| Negative disclaimer | No sourced constraint in the sentence | The sentence itself names the population, setting, comparator or measured limit | Revise: “We do not claim this generalises.” Keep: “We do not claim these results extend beyond the 42 participants in one centre.” |
| Generic limitation | No named boundary | A design or measurement detail is attached | Revise: “Although this study has limitations…” Keep: “Because the cohort was retrospective and single-centre, the estimate may not transfer to prospective settings.” |
| Generic future work | No authorized specific step | The outline authorizes a concrete next measurement or comparison | Revise: “Further research is needed.” Keep: “A prospective cohort should measure the same marker at 12 months.” |

Chinese equivalents follow the same test:

| 中文反例（改写） | 中文正例（保留） |
|---|---|
| 「本研究并不声称具有普遍性。」 | 「本研究不声称结果可外推至纳入标准以外的 42 名受试者。」 |
| 「尽管本研究存在一定局限……」 | 「由于为单中心回顾性队列，该估计可能不适用于前瞻性人群。」 |
| 「未来仍需进一步研究。」 | 「后续需在同队列 12 个月时复测该指标。」 |

Two rules follow from the table:

1. An anchor protects the qualifier, not the surrounding prose. If the anchor
   sits in the same sentence as a redundant hedge, keep the anchor's wording and
   remove only the hedge.
2. `keep` is binding during drafting. Do not delete a protected qualifier to make
   a paragraph read more confidently, and do not relocate it to another paragraph
   so it no longer constrains the claim it belongs to.

The deterministic patterns in `config.json` locate candidates and propose a
decision from surface evidence. They do not decide whether a limitation is real
in the study's own terms; that judgement stays with the model, and a disagreement
with the proposed decision must be explained in `review_notes` rather than left
silent.
