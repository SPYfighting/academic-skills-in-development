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
