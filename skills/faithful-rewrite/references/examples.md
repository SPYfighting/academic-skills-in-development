# Short synthetic examples

These examples are invented to illustrate the workflow. They are not P01 or fixed-case answers.

## Example 1 — plan state and order

**Original**

> [E01] 众所周知，本方案发挥着不可替代的作用。系统拟先完成实验室标定，再开展现场测试，尚未开展现场验证。

**Diagnosis**: stock opener, empty evaluation, and a plan that must remain a plan.

**Replacement**

> 系统拟先完成实验室标定，再开展现场测试，尚未开展现场验证。

**Fidelity rows**

| Point | Original | Revised | Status |
|---|---|---|---|
| Plan state | 拟 | 拟 | preserved |
| Order | 先完成实验室标定，再开展现场测试 | 先完成实验室标定，再开展现场测试 | preserved |
| Uncompleted state | 尚未开展现场验证 | 尚未开展现场验证 | preserved |
| Stock evaluation | 发挥着不可替代的作用 | — | deleted (stock phrasing) |

## Example 2 — constructed example is not data

**Original**

> [E02] For example, if the temperature is 40 °C, the system will flag the sample; this is a constructed example, not measured data.

**Replacement**

> At 40 °C, the system will flag the sample in this constructed example; the value is not measured data.

**Why it works**: the condition, value, action and non-measured status remain explicit. The rewrite does not turn the example into a result.

## Example 3 — citation ownership and exception

**Original**

> [E03] 先前研究报告识别率为 95% [1]；本方案将该值作为设计目标，尚未验证。该结果不适用于所有叶片类型。

**Replacement**

> 先前研究报告的识别率为 95% [1]。本方案以该值为设计目标，尚未验证；该结果不适用于所有叶片类型。

**Why it works**: the citation stays with the prior report, the design target remains unverified, and the exception keeps its original scope.

## Example 4 — trait direction, exception and null model

**Original**

> [E04] 观测多样性低于零模型预期，说明氮添加显著降低了多样性。种子质量整体下降，只有豆科物种例外。

**Replacement**

> 观测多样性低于零模型预期。种子质量总体下降，豆科物种为例外。

**Why it works**: the null-model comparison remains a comparison, the causal claim is removed, the seed-mass direction stays negative, and the legume exception keeps its exclusive scope.

## Example 5 — self-report versus interaction sequence

**Original**

> [E05] Participants reported that code-switching helped them explain technical terms. The interaction sequence showed the teacher repeating a term after a student used it in Chinese.

**Replacement**

> Participants said code-switching helped them explain technical terms. In the interaction sequence, the teacher repeated a term after a student used it in Chinese.

**Why it works**: the first sentence remains participant self-report; the second remains an observed sequence. The rewrite does not turn either into a general learning effect.

## Example 6 — false contrast and repeated closer

**Original**

> [E06] This framework is not just a diagnostic tool; it is a roadmap for better decisions. That is the real win.

**Replacement**

> This framework supports diagnosis and decision-making.

**Why it works**: the negative half names no real alternative, and the closer only repeats the claim. The replacement keeps both supported functions without staging.

## Example 7 — defensive disclaimer versus necessary limit

**Original**

> [E07] We do not claim that these cases represent every context. The analysis focuses on three hospitals from 2015 to 2023.

**Replacement**

> The analysis focuses on three hospitals from 2015 to 2023.

**Why it works**: the first sentence is a defensive restatement of scope; the second gives the actual boundary. If the source instead said the design cannot estimate population effects, that limitation would stay.

## Example 8 — Chinese redundant verb and stacked modifier

**Original**

> [E08] 本研究正在对系统进行全面测试，并计划在周五进行配置调整。该测试用于对系统的稳定性进行验证。

**Replacement**

> 本研究正在全面测试系统，并计划在周五调整配置。该测试用于验证系统稳定性。

**Why it works**: direct verbs replace redundant “进行”, while the ongoing state, plan, date, purpose and object remain unchanged.
