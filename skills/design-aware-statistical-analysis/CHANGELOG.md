# Changelog

## statistical-inference-v2.0.0 — 2026-12-09（本地第二次提交候选，未提交）

- **唯一变量**：新增真实 `task.md`/`output_contract` 到分析计划的编译与预检门控。`preflight.py` 保留任务行级原文、编译契约叶子、检查逐项绑定和引用；`analyze.py` 强制当前 plan/task/profile 哈希对应的 passed 预检；`verify.py` 增加计划覆盖与证据 QA。
- **保持不变**：`stats_methods.py` 统计公式与 `discover.py` 不变；不自动推断设计、单位、配对、端点或方法；任务指定方法优先，零方差/小样本和未知单位仍诚实降级。
- **v1 回归**：9 项统计单测通过；7 类场景全部达到预期状态且 QA 通过（16/12/13/10/10/10/12 项检查）。最小合成例 completed、无契约缺口、18 项 QA 通过。
- **新增正负测试**：5 项通过；实际覆盖完整计划、漏任务绑定、必填契约漏项、过期计划 fail-closed，以及不猜设计/单位/配对/方法。
- **真实数据本地验证**：复用本机既有 UCI Concrete(1030)、Iris(150)、Wine(178) 快照做非官方计划/执行验证；三个预检均通过、契约缺口均为零，36 项独立回算全通过。Wine 因来源未提供单位保留人工确认并标为 partial。未把这些运行称为平台正式案例、白板或得分。
- **平台状态**：未调用提交、未执行 git 操作、未产生 v2 平台分数。v1 attempt `152499` 为 69.3333/100，Harbor 只有通用摘要，未据此推断任何分项失分。
- **回滚条件**：若固定案例因预检过度阻断、合法任务行无法绑定、有效计划被误判，或 v2 实测低于 v1，则回滚到 `outputs/submission` / `statistical-inference-v1.0.0`，不用新增统计功能掩盖回退。

## statistical-inference-v1.0.0 — 2026-12-09

- 首个设计感知基线：显式独立/配对/多组/分类计划、任务方法优先、效应量与区间、质量台账、SQLite 只读和独立 QA。
- 本地 9 项单测和 7 类合成场景通过；最小例 Welch 结果独立回算一致。
- attempt `152499`：Harbor **69.3333/100**（partial），`trace_factor=1`，`scoreIsFinal=true`。摘要仅 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`，没有分项或具体错误。
