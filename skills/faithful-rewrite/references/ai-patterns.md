# AI-pattern diagnostic taxonomy

Use this file as a diagnostic aid, not a word blacklist. The source manuscript and the editor's commission decide whether a pattern is a real problem. Never add a fact, number, citation, mechanism or research state to make a rewrite sound more specific.

## How to run the pattern sweep

1. Diagnose the whole numbered paragraph before editing. Mark the strongest pattern first.
2. Choose the smallest move that fixes the pattern: delete staging, merge repetition, state the relation directly, restore scope, or calibrate the verb.
3. Keep a contrast, exception, hedge or limitation when it carries information. A pattern is not permission to delete a protected point.
4. Record one primary `pattern_code` in `edits.json`; mention secondary patterns in `issue`.
5. After the first draft and again after `build_result.py`, sweep for residual patterns. Recheck facts, citations, status and claim strength after every style edit.

Strong patterns such as `STAGING_NOT_BUT`, `CLOSER_REPEAT`, `CHAT_RESIDUE` and `DEFENSIVE_DISCLAIMER` can justify an edit on one clear sighting. Weak signals such as a single dash, passive sentence or four-character phrase need context.

## Pattern table

| Code | Signal | Preferred move | Fidelity guardrail |
|---|---|---|---|
| `STAGING_NOT_BUT` | “不是 X，而是 Y”“not just X but Y”“X rather than Y” used only to add weight | State Y directly | Keep the contrast when both halves carry distinct information or correct a real source distinction. |
| `CLOSER_REPEAT` | “这就是意义所在”“This shows the importance…”“Overall/Ultimately” repeating the prior claim | Delete the closer or merge it into the claim | Keep a closer that adds a real consequence, boundary or result. |
| `FORCED_TRIAD` | Three parallel items used only to create rhythm | Keep the informative items and state their actual relation | Do not drop a third item when it is a separate method, trait, condition or limitation. |
| `REPEATED_OPENER` | Every sentence begins with “本文/本研究/此外/首先” or the same English opener | Vary openings and remove signposting | Preserve paragraph function, order and attribution. |
| `DASH_CONNECTOR` | Dashes used as the default connector across the paragraph | Use a direct clause, colon or separate sentence | Keep a dash when it marks a genuine parenthetical or technical relation. |
| `STACKED_QUALIFIER` | “may potentially suggest”“可能或许”“could possibly” | Keep one calibrated qualifier | Do not remove real uncertainty or change its source. |
| `PASSIVE_MISSING_SUBJECT` | Passive voice hides who observed, reported or proposed | Restore the source's agent when known | If the agent is unknown, keep the passive; never invent an actor. |
| `AI_WORD` | “赋能、闭环、抓手、重塑、革命性” or empty English abstractions | Replace with the source's concrete action or object | A technical term supplied by the source stays exact. |
| `INFLATED_SIGNIFICANCE` | “不可替代、重大意义、彻底解决、undoubtedly proves” | Delete the evaluation or restore the evidence-supported claim | Do not turn an evaluation into a measured result. |
| `VAGUE_ASSOCIATION` | “与……密切相关”“is closely linked to” without a stated relation | Keep only the relation the source supports | Do not convert association into causation. |
| `SALES_LANGUAGE` | “梦想天堂、强大无比、best-in-class” | Remove promotional wording | Subjective author evaluation may remain if it is itself the source content. |
| `BORROWED_AUTHORITY` | “专家认为、权威表明” without a traceable source | Keep the attribution and its limitation, or flag it | Never invent an expert, institution, report or date. |
| `CHAT_RESIDUE` | “希望这对你有帮助”“作为 AI”“Let me know” | Delete the wrapper | Do not delete a genuine author note that the commission says to preserve. |
| `DEFENSIVE_DISCLAIMER` | “本文不声称……”“This does not prove…” used only to anticipate criticism | State the positive scope or the actual finding | Keep the negative statement when it is the study's real boundary or the claim's necessary condition. |
| `NECESSARY_LIMIT` | A limitation that affects validity, interpretation, design or safe use | Keep it once, next to the claim it limits | Never delete it merely to sound confident. |
| `CN_STACKED_DE` | Long chains of “的” that obscure the modifier relation | Split or reorder the noun phrase | Preserve every modifier and technical term. |
| `CN_DO_VERB` | “进行＋动词” used redundantly | Use the direct verb | Keep tense, completion, frequency, scope and result. |
| `CN_PASSIVE_STACK` | Multiple “被” constructions in one sentence | Restore known agents and split relations | Keep unknown agents passive; “被认为有关” is not “导致”. |
| `CN_FOUR_CHAR_PARALLEL` | Empty four-character parallelism or synonymous stacking | Keep the concrete properties and state them plainly | Four-character rhythm is not an error by itself; preserve real lists. |
| `CN_AS_DEVELOP_OPENER` | “随着……的快速发展” with no independent information | Delete the background opener | Keep real trends, time bounds and causal content. |
| `CN_STOCK_CLOSER` | “总而言之，让我们拭目以待” or repeated praise | Delete the empty closer | Keep a real summary, emotion or action plan when the source contains it. |

## Second-pass questions

- Does any sentence only announce importance instead of adding a proposition?
- Does any contrast name something no one claimed?
- Does any closer repeat the paragraph?
- Is a triad or dash pattern doing the work of logic?
- Are qualifiers stacked, weakened or removed?
- Is a defensive sentence protecting against an imaginary objection rather than defining scope?
- Did a style edit change an actor, evidence type, comparison direction or claim strength?
