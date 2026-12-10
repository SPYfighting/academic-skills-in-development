# Changelog

## statistical-inference-v3.0.0 — 2026-12-10（本地第三次提交候选，未提交）

- **基线**：v2 / `5132a41b9d18f02c0b99c7505a50c8c23deaf2a6` / `statistical-inference-v2.0.0`；attempt `152665` = **70.0**，为当前冠军。
- **唯一变量**：新增逐分析、数值绑定的结构化解释卡及 QA。`interpretation.py` 只复制当前分析数值并生成算术方向、单位/无量纲口径和保守解释；描述、completed、limited、failed 均有卡。卡片进入各分析 JSON、`result.json`、`analysis/interpretation_index.json` 和报告；`verify.py` 检查同源数值、方向、单位、p 分类、报告和索引。
- **明确不变**：`stats_methods.py`、`discover.py`、`preflight.py` 不变；检验选择、任务方法优先、设计/单位/配对/端点/排除原则、CI、多重控制和小样本/零方差降级不变。未夹带门控放宽或通用格式支持改动。
- **继承回归**：v2 的 9 项统计单测和 5 项预检测试通过；7 类场景全部达到预期状态且 QA 通过（41/37/38/35/35/35/37 项）。最小例 completed、无契约缺口、66 项 QA 通过，另有 14 项独立最小例检查通过。
- **新增正负测试**：7 项通过；正向覆盖描述、推断、配对、limited、failed 和数值不变，负向实际验证缺卡、p 篡改、方向反转、索引不一致均被 QA 拒绝。
- **数值一致性**：同一科学输入下对 15 个分析执行 482 项精确 JSON 比较，0 失败；v2 的所有既有分析字段逐字段不变，每个分析只新增 `interpretation_record`，卡内关键数值与父分析一致。
- **本地非官方 UCI 验证**：只读复用旧题既有 Concrete(1030)、Iris(150)、Wine(178) 快照；v2/v3 跑同一批自写输入。v3 三者预检通过、契约缺口为零，QA 60/62/60 全通过，36 项独立 SciPy/statsmodels 回算通过。Wine 因来源无单位保留 null 和人工确认并标为 partial。未把这些运行称为平台正式案例、白板、答案或得分。
- **平台状态**：未调用平台提交、未执行 git 操作、未产生 v3 attempt 或分数。指定 tag URL 已写入，但远端未发布、未声称匿名 HTTP 200。
- **回滚条件**：若任何既有统计字段变化、继承测试/场景/独立回算回归、解释卡篡改未被检出、limited/failed 被包装为成功、为解释而猜科学语义、包审计失败，或平台实测回退且无法区分波动与回归，则回到 `outputs/v2/submission` / `statistical-inference-v2.0.0`，不堆新功能掩盖回退。

## statistical-inference-v2.0.0 — 2026-12-09/10（第二次提交，当前冠军）

- **唯一变量**：新增真实 `task.md`/`output_contract` 到分析计划的编译与预检门控。`preflight.py` 保留任务行级原文、编译契约叶子、检查逐项绑定和引用；`analyze.py` 强制当前 plan/task/profile 哈希对应的 passed 预检；`verify.py` 增加计划覆盖与证据 QA。
- **保持不变**：`stats_methods.py` 统计公式与 `discover.py` 不变；不自动推断设计、单位、配对、端点或方法；任务指定方法优先，零方差/小样本和未知单位仍诚实降级。
- **本地验证**：v1 的 9 项统计单测与 7 类场景通过；新增 5 项预检正负测试通过；真实本机 UCI 非官方验证 36 项独立回算通过；包审计通过。
- **发布与提交**：发布提交 `5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`，tag `statistical-inference-v2.0.0`；attempt `152665`，job `122907`。
- **平台结果**：**70.0/100**，相对 v1 **+0.6667**。该幅度接近评估波动，不能据此声称预检门控已证实有效。Harbor 摘要仍为通用文本，无分项，不能推断评分细则。

## statistical-inference-v1.0.0 — 2026-12-09

- 首个设计感知基线：显式独立/配对/多组/分类计划、任务方法优先、效应量与区间、质量台账、SQLite 只读和独立 QA。
- 本地 9 项单测和 7 类合成场景通过；最小例 Welch 结果独立回算一致。
- attempt `152499`：Harbor **69.3333/100**（partial），`trace_factor=1`，`scoreIsFinal=true`。摘要仅 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`，没有分项或具体错误。
