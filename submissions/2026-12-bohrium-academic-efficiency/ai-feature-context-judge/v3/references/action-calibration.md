# Context-sensitive action calibration

Use this guide after recovering the candidate anchor and reading the supplied context. It calibrates the existing `handling_direction`; it does not add an output field, replace the strict binary verdict, or authorize rewritten prose.

## 1. Separate presence from problem

An AI-like opener, comparison, enumeration, summary, or emphasis pattern is only an observable feature. It becomes an editing problem only when the supplied context shows a concrete cost, such as empty repetition, obscured reasoning, unsupported inflation, inappropriate register, or loss of a needed distinction. Conventionality, predictability, and personal dislike are not sufficient reasons to revise.

Read five axes before choosing an action:

1. **Academic register and section role.** Methods enumerations, formal definitions, calibrated comparisons, and limitation statements may be conventional because they do useful work. Assess the current section, not a generic list of “AI words.”
2. **Audience.** An emphasis or signpost may help interdisciplinary or clinical readers locate a safety boundary. Do not remove it merely because a specialist would not need it. Conversely, audience interest does not justify hype.
3. **Author intent and editorial scope.** Identify whether the author intends emphasis, contrast, caution, transition, or methodological transparency. Scope and locked spans override stylistic preferences.
4. **Local versus global function.** Check the sentence, adjacent sentences, paragraph, section, and any named cross-section dependency. Distinguish a removable local opener from repetition or template organization spanning the whole candidate. Never expand treatment beyond that candidate.
5. **Fidelity constraints.** Before choosing an action, list the facts and stance that must survive: research objects, numbers, comparison direction, terminology, method order, conditions, negation, uncertainty, causal strength, evidence and conclusion boundaries, and authorial tone. Necessary scientific qualifiers, facts, and tone must not change.

## 2. Verdict and action are different decisions

First give exactly one verdict, `应保留` or `应修改`. Then begin `handling_direction` with exactly one action label and a Chinese colon: `保留：`, `微调：`, `重写：`, or `需证据：`.

| Action | When to use it | Verdict compatibility | Required handling direction |
|---|---|---|---|
| `保留` | The observed form has a needed function, fits the context, or has no demonstrated editorial defect. | Normally `应保留`. | Name the function and invariants to protect; make no stylistic change. |
| `微调` | A real but local problem can be repaired by cleaning a specific opener, redundancy, or tonal excess while the remaining expression works. | Requires `应修改`. | Name only the local object to adjust and every scientific qualifier, fact, and tone to preserve. |
| `重写` | The whole candidate is severely templated or information-free and local cleanup cannot restore its required function. This is a last resort, not the default for stock phrasing. | Requires `应修改`. | Limit the direction to the candidate; name verified content to recover and invariants to preserve. Never supply replacement prose. |
| `需证据` | The appropriate decision depends on missing or conflicting factual support, or the candidate overstates the supplied evidence. Missing corroboration alone does not prove a defect. | Use `应修改` when supplied materials demonstrate overclaim or conflict; use `应保留` when no editing defect is established but verification remains open. | Identify the exact support to verify and prohibit inventing facts or changing certainty, causality, scope, or tone before verification. |

Choose the least intervention that resolves the demonstrated problem. `微调` and `重写` are not rewards for detecting stronger AI style. A `重写` label is a recommended handling level only: the deliverable remains a judgment, not a rewrite. If the required action would damage a locked span or a fidelity invariant, stop escalating and use `保留` or `需证据` as applicable, recording unresolved limits in `uncertainties`.

## 3. Synthetic coverage examples

These are constructed calibration examples, not P01/M02, fixed-case answers, or official results.

### A. Functional form: keep despite an AI-like pattern

Candidate: `First, we recruited participants; second, we measured outcomes; third, we analyzed the data.`

Context: the Methods section and research record confirm that this is the actual procedure and order.

- Verdict / action: `应保留` / `保留`.
- Reason: enumeration encodes reproducible method order rather than decorative organization.
- Direction must protect recruitment, measurement, analysis, and their sequence.

### B. Mild style issue: adjust locally, not globally

Candidate: `值得注意的是，结果可能提示X与Y相关。`

Context: the opener occurs once in Results, adds no emphasis required by the author or audience, and the research record supports only a possible association.

- Verdict / action: `应修改` / `微调`.
- Reason: the opener is locally redundant; the qualified result is informative.
- Direction may clean only the opener. It must preserve `可能`, `相关`, X, Y, and the cautious tone; it must not create a causal or definitive claim.

### C. Severe template: candidate-scoped rewrite direction only

Candidate: `本研究内容丰富、结构完整，首先体现理论价值，其次体现实践价值，最后体现推广价值，具有十分重要的意义。`

Context: the entire candidate is generic significance packaging, while supplied notes contain the actual research question, method, and bounded result that the candidate is supposed to summarize.

- Verdict / action: `应修改` / `重写`.
- Reason: no local opener removal can restore the missing summary function; the whole candidate is the demonstrated problem.
- Direction must say to reorganize only around the supplied question, method, and bounded result, without writing replacement prose or inventing impact. Do not extend treatment to the manuscript.

### D. Evidence risk: verify rather than stylistically sanitize

Candidate: `结果表明，X导致Y。`

Context: the supplied design is observational and supports an association; no causal identification evidence is supplied.

- Verdict / action: `应修改` / `需证据`.
- Reason: causal strength exceeds the supplied evidence; this is not a stock-phrase issue.
- Direction must request causal-support verification, preserve the observed association and research objects, and forbid inventing a mechanism or a stronger conclusion. If adequate causal evidence were supplied, the same wording would require a fresh contextual judgment rather than automatic revision.

### E. Evidence absent but no defect established: do not manufacture an edit

Candidate: `该量表具有良好的信度。`

Context: no reliability coefficient is included, but no supplied material contradicts the statement and the author scope does not request a methods audit.

- Verdict / action: `应保留` / `需证据`.
- Reason: missing corroboration is an uncertainty, not proof that the statement is false or stylistically defective.
- Direction must identify reliability evidence for verification and prohibit inventing coefficients or rewriting the claim as a different fact.

## 4. Same sentence, different context, different action

Candidate in both contexts: `值得注意的是，未校正分析中的关联可能并不稳健。`

**Context 1 — keep.** This is the only statement of the limitation; the author explicitly intends to caution clinical readers, and no later paragraph repeats it.

- `应保留` / `保留`：保护首次出现的未校正分析限制，以及`可能`所表达的不确定性和谨慎语气，不作风格清理。

**Context 2 — local adjustment.** The immediately preceding sentence already states the same limitation with the same scope; the editorial scope asks to remove immediate redundancy and specifies no special emphasis intent.

- `应修改` / `微调`：只处理当前候选的即时重复或空泛提示，保留前句完整限制；不得删除`未校正分析`、`可能`或改变谨慎语气。

The phrase did not change; its function, audience, intent, and surrounding information did. This is the required calibration behavior.
