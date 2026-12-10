# Changelog

## statistical-inference-v4.0.0 — 2026-12-10（本地第四次定向优化候选，未提交）

- **回退复盘**：v1 attempt `152499`=69.3333；v2 attempt `152665`=70.0，为当前冠军；v3 attempt `153159`=69.6667，相对 v2 **−0.3333**。v3 解释卡变量只记为未转化增益；Harbor 无分项，不武断归因。v4 从 v2 原样复制，不继承 v3 的 `interpretation.py` 或解释卡 QA，v3 保留归档。
- **唯一变量**：只为 completed paired-long paired-t 新增独立数值复核/QA。`verify.py` 从清洗长表重建 subject-condition 配对，检查 n、t、df、p、after−before 均值及 CI、Cohen dz 和 `post minus pre` 方向。
- **保持不变**：`analyze.py`、`stats_methods.py`、`discover.py`、`preflight.py`、既有测试和场景生成器不变；不改统计执行/公式、预检门控、设计/单位/配对原则、显式方法优先级或解释文本。
- **继承回归**：v2 的 9 项统计单测、5 项预检测试和 7 类场景全部通过。QA 数为 16/12/13/**19**/10/10/12，仅 paired-long 从 10 增至 19；零方差仍 `partial/limited`，SQLite 显式方法优先不变。
- **新增正负测试**：5 项通过。正向独立复算 paired-long；对真实 `result.json` 篡改 statistic、p、CI 下限和方向，verify 均退出 1 且对应 QA 失败。
- **精确一致性**：v2/v4 对相同输入的 7 类场景、最小例和 3 个 UCI 本地验证集，共 15 个分析、**508 项精确比较 0 失败**；覆盖全部既有分析字段、嵌套数值、逐分析 JSON 与报告/解释字节，无统计数值变化。
- **真实数据本地验证**：本地非官方 UCI 36 项独立回算全部通过；Concrete/Iris completed，Wine 因无单位保持 partial。未将其称为平台正式案例、白板、答案或得分。
- **平台与发布状态**：未平台提交、未 dry-run、未执行 git 命令、未产生 v4 attempt/bundle/分数；指定 URL 尚未发布或匿名验证。配额仍按 3/5，保留最后 1 次。
- **回滚条件**：任何既有分析字段或解释文本变化、继承测试/场景/UCI 回归、paired-long 误报或篡改漏检、QA 越出单变量范围、包审计失败，或未来平台实测回退且无法区分波动与实现回归时，回滚到 v2 冠军。

## statistical-inference-v3.0.0 — 2026-12-10（第三次提交，已归档）

- 唯一变量为逐分析、数值绑定的结构化解释卡及 QA；attempt `153159` 实测 **69.6667**，相对 v2 **−0.3333**。该变量记为未转化增益，保留归档但不作为 v4 基线。Harbor 摘要无分项，不能据此确认回退原因。

## statistical-inference-v2.0.0 — 2026-12-09（第二次提交，当前冠军）

- **唯一变量**：新增真实 `task.md`/`output_contract` 到分析计划的编译与预检门控。`preflight.py` 保留任务行级原文、编译契约叶子、检查逐项绑定和引用；`analyze.py` 强制当前 plan/task/profile 哈希对应的 passed 预检；`verify.py` 增加计划覆盖与证据 QA。
- **保持不变**：`stats_methods.py` 统计公式与 `discover.py` 不变；不自动推断设计、单位、配对、端点或方法；任务指定方法优先，零方差/小样本和未知单位仍诚实降级。
- **v1 回归**：9 项统计单测通过；7 类场景全部达到预期状态且 QA 通过（16/12/13/10/10/10/12 项检查）。最小合成例 completed、无契约缺口、18 项 QA 通过。
- **新增正负测试**：5 项通过；实际覆盖完整计划、漏任务绑定、必填契约漏项、过期计划 fail-closed，以及不猜设计/单位/配对/方法。
- **真实数据本地验证**：复用本机既有 UCI Concrete(1030)、Iris(150)、Wine(178) 快照做非官方计划/执行验证；三个预检均通过、契约缺口均为零，36 项独立回算全通过。Wine 因来源未提供单位保留人工确认并标为 partial。未把这些运行称为平台正式案例、白板或得分。
- **平台状态**：attempt `152665` 实测 **70.0/100**，相对 v1 **+0.6667**，为当前冠军。该幅度接近评估波动，不能证明预检门控已证实有效；Harbor 只有通用摘要，未据此推断任何分项失分。
- **回滚条件**：若固定案例因预检过度阻断、合法任务行无法绑定、有效计划被误判，或 v2 实测低于 v1，则回滚到 `outputs/submission` / `statistical-inference-v1.0.0`，不用新增统计功能掩盖回退。

## statistical-inference-v1.0.0 — 2026-12-09

- 首个设计感知基线：显式独立/配对/多组/分类计划、任务方法优先、效应量与区间、质量台账、SQLite 只读和独立 QA。
- 本地 9 项单测和 7 类合成场景通过；最小例 Welch 结果独立回算一致。
- attempt `152499`：Harbor **69.3333/100**（partial），`trace_factor=1`，`scoreIsFinal=true`。摘要仅 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`，没有分项或具体错误。
