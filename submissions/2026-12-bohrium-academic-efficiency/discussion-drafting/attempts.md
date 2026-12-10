# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 版本 |
|-|-|-|-|-|
| 2026-12-09T13:23:47Z | 152495 | **67.0** | scored / partial；job 122745；配额 1/5 | v1 / `discussion-drafting-v1.0.0` |
| 2026-12-09T15:11:02Z | 152662 | **72.6667** | scored；job 122904；配额 2/5 | v2 / `discussion-drafting-v2.0.0` |
| 2026-12-10T02:45:24Z | 153155 | **74.0** | scored / partial；job 123398；配额 3/5 | v3 / `discussion-drafting-v3.0.0` |

## attempt 152495

- 路线：`playground submit`，Harbor external verifier；模型/框架自报 `SciMaster`。
- 发布提交：`0879f77b362ee41437740626076ac3015f8f3cb2`。
- dry-run：通过；18/18 轨迹事件可用；dry-run bundle SHA-256 `41ab4004aef5048717dff0a96887780413ff052a8e474840828a3ed43107508f`。
- 正式 bundle：`work/playground-arm-v1-formal.zip`，193,587 bytes，45 entries；SHA-256 `d82896916211a167d7f47a059b4bb689670f5b388487085269a7a2645ba1c90c`。
- 首次假设：来源三层分流、主张—证据绑定和防御表达语义复核能形成完整、可编辑且字数合规的讨论。
- 验证边界：公开固定案例包因无 Vouch 凭据未获得；本地仅验证中英合成案例和失败路径，未声称官方三案结果。
- 评分：Harbor reward 0.67，`trace_factor=1`，`scoreIsFinal=true`；摘要为 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`。
- 复盘：首次基线为 67/100；公开反馈没有分项或具体失败案例，不能据此断定是科学保真、文风还是交付字段失分。下一版需形成一个可检验的单变量假设后再提交。
- 下一步：页面 5 次规则优先于 `countsTowardQuota=false`，保守按已用 1 次处理；保留剩余 4 次。

## v2 本地候选（非 attempt）

- 日期：2026-12-09；目录 `outputs/v2/submission/`，版本 `discussion-drafting-v2.0.0`。
- 唯一变量：真实公共 `output-requirements.md` 存在时，不再把“无 inline output_contract”误记为未解决不确定性；契约来源全缺失时仍保留 warning/`partial`。
- v1 attempt 152495 仍为唯一已评分基线（67/100）。通用摘要没有分项，v2 不据此声称失分原因或预期分数。
- 验证：v1 原套件对 v1/v2 各 13 条命令、6 组断言通过；公共契约中英 A/B 和缺契约路径 15 条命令、3 组断言通过；严格包审计 17 个文本文件、82,614 bytes、0 error。详见 `work/v2-验证记录.md`。
- 发布提交：`5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`；固定 tag 的目录、SKILL 和示例 SVG 匿名 HTTP 200；本轮轨迹 18/18 可用。
- dry-run：通过；bundle `7f11203e1bed5ee4f612451d4e5ac7d9f47f1da006161b5f312397f3b66cc74e`，204,163 bytes。
- 正式提交：attempt `152662`，job `122904`；bundle `work/playground-arm-v2-formal.zip`，204,163 bytes，47 entries；SHA-256 `012382d6a85f19ff67628f9183373c2ae54d607223b486fd0266b944582406bc`。
- 状态：scored，Harbor reward **0.726667**（72.6667/100），相对 v1 **+5.6667**，为当前冠军；配额 2/5，剩 3 次。
- 评分摘要仍为 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`，无分项或逐案反馈；不据此臆测失分点。

## v3 / attempt 153155

- 日期：2026-12-10；目录 `outputs/v3/submission/`，版本 `discussion-drafting-v3.0.0`。
- 唯一变量：`result.artifacts` 由 v2 的固定两项改为最终实际存在的完整契约必需产物集合；附加必需产物缺失仍退出 2/`failed`，且不伪列为已交付。
- 保留 v2 公共契约状态修复及全部科学写作、证据、字数与防御性表达规则。
- 功能回归合计 81 条辅助脚本命令、28 组断言通过；严格包审计 17 个 UTF-8 文本文件、0 error。详见 `work/v3-优化方案与假设卡.md`、`work/v3-验证记录.md` 和 `work/v3-tests/`。
- 发布提交：`b7719dffd52a547c599db043f69abea86207659f`；固定 tag 的作品目录、SKILL 和示例 SVG 匿名 HTTP 200；本轮轨迹 18/18 可用。
- dry-run：通过；bundle SHA-256 `a9f6eaaba09f20e997c4eeeb691fb7baee5b7be2ebd19af4e64d31e5d884a9f0`，214,643 bytes。
- 正式提交：attempt `153155`，job `123398`；bundle `work/playground-arm-v3-formal.zip`，214,643 bytes，47 entries；SHA-256 `c6f7e291e1e6aef1020cd814a2830fbd73d62f71c8f7e574ba805907cebf3fc9`。
- 结果：**74.0/100**，Harbor reward 0.74，`trace_factor=1`，`scoreIsFinal=true`；较 v2 的 72.6667 **+1.3333**，成为新冠军；配额 3/5，剩 2 次。
- 评分摘要仍为 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`，无分项；本轮不继续提交第四版。

## v4 本地候选（非 attempt）

- 日期：2026-12-10；目录 `outputs/v4/submission/`，候选 tag `discussion-drafting-v4.0.0`；仅本地制备与验证，未提交平台、未执行 dry-run 或 git。
- 当前冠军：v3 attempt `153155` = **74.0/100**，较 v2 **+1.3333**；Harbor 摘要仍只有通用文本，无分项，不据此猜测评分细则。
- 唯一变量：对真实 `output_contract.required_result_fields` 显式声明的 result 字段执行最终存在性检查。v3 缺字段可错误 `success`；v4 缺字段按名报错、退出 2/`failed`，通过 `result_extra` 提供字段时正常成功。
- 保留 v2 的公共契约状态归属与 v3 的 `result.artifacts` 完整登记，不修改无关正文、证据、数值、字数、防御性表达或产物发现规则。
- 实测：继承代表性套件、公共契约套件、产物清单 A/B 与新增字段正负 A/B 合计 **133 条辅助脚本命令、45 组断言**通过；严格包审计与语法检查另计。详见 `work/v4-优化方案与假设卡.md`、`work/v4-验证记录.md` 和 `work/v4-tests/`。
- 配额仍为 **3/5**；本地候选不占次数。若后续获授权作为第 4 次提交，提交后保留最后 **1** 次用于看到反馈后的收尾。
- 回滚：任一继承行为回归、新字段正向/负向不符合预期、无关正文/evidence/数值/清单出现非预期差异或严格包审计失败，均不提交并回到 v3；若正式结果显示 v4 回退，下一版回到 v3 发布提交 `b7719dffd52a547c599db043f69abea86207659f`。
