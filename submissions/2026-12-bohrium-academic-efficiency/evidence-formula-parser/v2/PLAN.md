# v2 假设卡：可执行复算见证

- 题目：`challenge-7c37626c`
- 日期：2026-12-13（Asia/Shanghai）
- 冠军基线：attempt `156936`，最终分 `63.6667/100`，`scoreIsFinal=true`；先前 `156828` 是格式拒绝，不计有效零分。
- 基线版本 / tag：`v1.0.3` / `formula-parser-v1.0.3`
- 基线 commit：`58ea84cf7dd5adbabde6cfc1c638b4053287f05d`（GitHub tag ref API 核实，object type=`commit`）
- 本地分支方式：仅复制 `outputs/v1/submission/` 到 `outputs/v2/submission/`；本任务不执行 Git、不提交平台。
- 目标版本 / 计划 tag：`v1.0.4` / `formula-parser-v1.0.4`
- 配额：已用 1/5，剩 4；本版准备不消耗配额。

## 唯一变量

只增加**可执行复算见证（executable recomputation witness）**：已有数值/量纲检查须显式展示输入原值与原单位、SI 换算、代入式、逐步计算值、结果、量纲判定、误差与容差通过状态。数值检查通过 `formula_id` 回链真实公式；未链接数值检查的公式保留原解析并给出未复算原因。除零、对数/根式定义域、缺失单位或未知输入只形成 `unable_to_determine` 见证，不伪造结果。

不改 MathML 解析、变量语义、推导链、受限 AST 运算规则、单位换算算法、容差算法、证据规则或 `output_contract` 回填算法；只在其结果上增加见证、公式回链和对应文档/QA。

## 对应评分点

- 实际效果：结果正确性、完整性、可核验性，尤其“数值代入能否按记录复跑”。
- 使用增益：减少手工换算、代入与误差核对。
- 创新增益：把符号解析与可执行数值证据明确区分，不把符号化简等同实验验证。
- 可靠体验：对量纲不一致、除零、定义域和纯符号输入给出可见边界。

## 可检验预期

1. 正例 `2 mA × 1000 ohm = 2 V` 的见证含原输入、SI 值 `0.002 A` 与 `1000 ohm`、代入步骤、结果 `2.0`、量纲/容差均通过。
2. 单位换算与量纲不一致分别被显示；不一致不会标记通过。
3. 除零、非正数对数及负数开方不产生数值结果，状态为 `unable_to_determine`，原因明确。
4. 未绑定数值检查的纯符号公式标记 `not_recomputed` 或来源计划给出的 `symbolic_only`/`insufficient_data`，含原因；没有补造输入或把符号化简写成实验验证。
5. 原公式、符号表、推导、证据与契约字段保留；v1 的 64 项回归检查继续通过。
6. 文本包通过共享 `bohrium/helpers/preflight_pkg.py --smoke`；`work/traces/v2.jsonl` 通过 CLI `trace validate`。

## 验证与回滚

- 用 `work/run_v2_selftest.py` 跑 v1 回归和新增见证正反例，报告写 `work/v2-selftest-report.json`。
- 用共享 preflight 的静态与空目录 smoke 检查，输出 `work/preflight-v2.json`。
- 只验证本地合成输入，不宣称官方案例提升或实验验证。
- 若原解析/契约回归、见证出现无来源数值、异常被标为通过或包/trace 检查失败，则回到 `formula-parser-v1.0.3`（commit `58ea84cf7dd5adbabde6cfc1c638b4053287f05d`），不叠加其他改动。
