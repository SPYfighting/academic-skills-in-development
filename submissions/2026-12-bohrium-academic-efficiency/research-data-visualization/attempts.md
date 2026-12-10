# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 说明 |
|-|-|-|-|-|
| 2026-12-08T07:23:36Z | 150524 | 68.3333 | scored / partial | 第 1 次；v1-deterministic-runner；skill commit `bbfd314`；job `120793`；配额 1/5 |
| 2026-12-08T09:59:05Z | 150671 | 68.3333 | scored / partial | 第 2 次；v2-contract-driven；skill commit `d2664a1`；job `120935`；配额 2/5 |
| 2026-12-08T15:16:02Z | 151084 | 71.0 | scored / partial | 第 3 次；v3-figure-design-visual-qa；skill commit `af05f09`；job `121335`；配额 3/5 |
| 2026-12-09T07:01:45Z | 151815 | 67.6667 | scored / partial | 第 4 次；v4-explicit-categorical-count-selection；skill commit `0fcc1276a00407b2e5eafced70f47e696b041fca`；job `122066`；相对 v3 -3.3333，回退；bundle SHA-256 `4263838e13cd364761c89636057f1c2ad5863564f4fad77170946a22d5ea03fd`；配额 4/5 |
| 2026-12-09T15:11:34Z | 152667 | 待评分 | submitted / queued | 第 5 次（最后）；v5-single-visual-qa-export；发布提交 `5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`；job `122909`；配额 5/5 |

## 详细记录

### attempt 150524

- challenge：`challenge-9562cc8d` / `ARMI:2611.000056v1`
- 提交方式：`playground submit`（Harbor 题）
- 模型/框架：`gpt-6.2-sol` / `Codex`
- 技能：`skills/research-data-visualization/`，commit `bbfd314bb6c60e0b1cdc760195571f6cba124fe6`
- dry-run：通过；bundle SHA-256 `3aa78e0b06dc4d1c853cbb8376cf8861b9d84d66ff303c6896ef9c8b4d2a07a6`，4,032,097 bytes
- 正式 bundle：`work/playground-arm-v1-formal.zip`，SHA-256 `6fb0becdfb61026a200b4f0cf5b6247461d93c06aa506c1c724da798520b9d34`，4,154,182 bytes，47 entries
- trace：本会话原生 Codex JSONL；`playground trace validate` 通过（692 events / 307 usable events）
- worker：job `120793`；2026-12-08T07:51:11Z 完成评分
- 配额：页面/API 元数据均为 5 次；已用 1 次
- 分数：**68.3333 / 100**（Harbor reward 0.68333333）
- 摘要：`Received and graded in full. Solid — refine for a more complete and rigorous solution.`
- GitHub：commit 目录、`SKILL.md`、示例 PNG 未认证 HTTP 200
- 本地验收：中文长表 21/21、Iris 20/20、Wine SQLite 21/21、宽表 13/13、Excel/JSON 13/13；显著性与损坏 plan/无数据降级通过

## 当前判断与下一步

- 第一次提交只验证“确定性 Runner + 完整产物链”基线，不预测隐藏分数。
- 第一次已出分 68.33；相对公开中位约 66 仅小幅领先，距公开最高 78.67 约 10.33。摘要指向完整性与严谨性，而非运行失败。
- 若失败：回到 commit `bbfd314`，只修复加载/语法/资源阻塞。
- 若有效但低于预期：从本基线分支，依据摘要只补一个最大缺口；保留最后一次收尾机会。

### attempt 150671

- challenge：`challenge-9562cc8d` / `ARMI:2611.000056v1`
- 提交方式：`playground submit`（Harbor 题）
- 模型/框架：`gpt-6.2-sol` / `Codex`
- 技能：`skills/research-data-visualization/`，commit `d2664a1e861db37bf5d38a48bc61ccc7cf3d5cbe`
- 单一改动：契约驱动执行；`contract` 子命令、`contract_report.json`、任务/输出契约覆盖 QA、类型感知 result 映射
- dry-run：通过；bundle SHA-256 `94427dfeaa1347434fc8e3e765722fd31fa2dcbdab66b3e248b84470c29baae0`，5,307,458 bytes，472 trace steps
- 正式 bundle：`work/playground-arm-v2-formal.zip`，SHA-256 `dc2865a782673400ab5709df8edae4c11d603e4425bbec755ee28d3142ed9d26`，5,328,614 bytes，59 entries
- trace：本会话原生 Codex JSONL；`playground trace validate` 通过（1066 events / 468 usable events）
- worker：job `120935`；2026-12-08T10:35:53Z 完成评分
- 分数：**68.3333 / 100**，相对 v1 delta **0.0**
- 摘要：`Received and graded in full. Solid — refine for a more complete and rigorous solution.`
- 配额：5 次；已用 2 次
- 本地验收：v1 全回归通过；契约语义案例 18/18；显式 plan 冲突保留并报告 warning
- GitHub：commit 目录、`SKILL.md`、示例 PNG 未认证 HTTP 200

## v2 当前判断与下一步

- 假设：契约驱动执行提升任务完成度、完整性与可核验性，使得分高于 68.33。
- 已出分 68.3333，与 v1 相同；契约驱动执行未带来可测量增益。
- 出分后先记录 delta 与摘要；若回退，回到 v1 `bbfd314`，不继续叠加。

### attempt 151084

- challenge：`challenge-9562cc8d` / `ARMI:2611.000056v1`
- 提交方式：`playground submit`（Harbor 题）
- 模型/框架：`gpt-6.2-sol` / `Codex`
- 技能：`skills/research-data-visualization/`，commit `af05f093fb7533f57546d5b2d5cb45405969ea09`
- 单一变量：科学图契约 + 多面板反冗余 + 精确尺寸导出 + 渲染后视觉 QA
- 新增：`figure_contract.json`、89/183 mm 精确画布、复合图、raw snapshot、palette contrast/grayscale screen、PDF→PNG visual QA、layout bbox 检查
- 调用简化：唯一必需入口 `all`；`contract` 仅诊断且不阻断
- dry-run：通过；bundle SHA-256 `8350b5e0b1f0480ad874ef333c0149f9e4888b5d224519106c4789e9592181bb`，9,838,583 bytes，782 trace steps
- 正式 bundle：`work/playground-arm-v3-formal.zip`，SHA-256 `0b7e236ea9b8b5783ed3b9f36920648e5cc44fdf555cebd6c74ba8aeef718255`，9,850,310 bytes，65 entries
- trace：本会话原生 Codex JSONL；`playground trace validate` 通过（1736 events / 779 usable events）
- worker：job `121335`；2026-12-08T15:59:46Z 完成评分
- 分数：**71.0 / 100**，相对 v1/v2 **+2.6667**
- 摘要：`Received and graded in full. Solid — refine for a more complete and rigorous solution.`
- 配额：5 次；已用 3 次
- 本地验收：v1/v2 全回归通过；v3-design 37/37、Iris 36/36、Wine 37/37；复合 PDF 182.9999 mm、PNG 2161 px / 299.9994 dpi；本地实际查看复合图
- 开源参考：K-Dense `06ce43d`、academic-figure-skill `1df994`、agent-lab `34133b`、claude-code-templates `ac80012`；仅借鉴设计，不复制源码
- GitHub：commit 目录、`SKILL.md`、复合图 PNG 未认证 HTTP 200

## v3 当前判断与下一步

- 假设：科学图契约、多面板与视觉 QA 能突破 68.33。
- 已出分 71.0，提升 2.6667；科学图契约、多面板与视觉 QA 形成正向增益。
- v3 成为当前最佳；后续若继续，只从 v3 `af05f09` 分支，先补最大剩余缺口，不回到 v2。

## v4 复盘与假设卡（提交前）

- 基线：v3 `af05f093fb7533f57546d5b2d5cb45405969ea09`，71.0/100；配额 3/5。
- 反馈证据：Harbor 仅返回通用摘要“Solid — refine for a more complete and rigorous solution.”，无 R/V/S、逐案或具体失败项。不得据此断言缺失的是视觉质量、统计正确性或导出。
- 观察到的实现差距：题面与 `references/chart-selection.md` 要求纯分类计数使用计数柱图；但自动规划器只在无数值列且没有显式任务图型时补计数图。任务明确要求 `count/frequency/频数/计数` 且表内还含数值列时，旧实现可能把 `compare` 触发成均值柱图，计数意图得不到唯一匹配。
- 单变量改动：`auto_plan` 增加中英文显式计数意图识别；识别后按任务提及顺序选择分类变量，生成 count 图并抑制均值柱图。
- 预期：提高明确分类计数任务的图型正确性和结果完整性；其他计划与统计、导出行为不变。
- 验证：新增混合列计数冒烟；运行原有完整回归集副本，覆盖中文长表、Iris、Wine SQLite、宽表、Excel/JSON、契约、双面板、显著性、损坏 plan 和无数据。
- 风险：关键词可能误识别包含 `count` 的复合表达；若 Harbor 无提升，保留 v3 为最高分版本，下一次只在评分证据允许的范围内验证另一个单变量假设。
- 提交状态：尚未创建本轮 attempt。

## v4 提交结果 — 2026-12-09

- v4 固定代码：`0fcc1276a00407b2e5eafced70f47e696b041fca`，公开分支 `feat/research-data-visualization-v4-count-selection`。
- Harbor dry-run：通过；真实轨迹验证通过（522 个 JSONL 事件、215 个可用事件）；最终提交包 `work/playground-arm-v4-formal.zip`，3,966,325 bytes，SHA-256 `4263838e13cd364761c89636057f1c2ad5863564f4fad77170946a22d5ea03fd`。
- 沙箱内创建请求曾返回 `fetch failed (ENOTFOUND)`。随后正式创建 attempt `151815`，job `122066`。
- 正式 bundle 3,966,325 bytes，SHA-256 `4263838e13cd364761c89636057f1c2ad5863564f4fad77170946a22d5ea03fd`，与已通过的 dry-run bundle 一致。
- 结果：**67.6667/100**，相对 v3 71.0 为 **-3.3333**；计数选型假设未转化为增益，判定回退。
- 配额元数据显示本次后已用 4/5 次。`countsTowardQuota=false` 与当期页面规则冲突时，按赛事页面口径保守计入。

## v5 最后一次本地候选（未提交）

- 基线回滚：从 v3 冠军 `af05f093fb7533f57546d5b2d5cb45405969ea09` 对应的 `outputs_v3/submission/` 复制，不继承 v4 计数选择改动。
- 唯一改动：补齐单图 `visual_qa/page-1.png`、JSON、result/artifacts 与 required QA；不新增图型、统计或规划功能。
- 验证：13/13 隔离回归符合预期；单图 PDF 渲染与 PNG-copy 降级均 25/25；关键图实际查看；v3/v5 单图计划、绘图数据一致，SVG/PNG 哈希一致。
- 文档：`work/v5-收尾方案与假设卡.md`、`work/v5-验证记录.md`、`outputs_v5/SUBMISSION.md`、`outputs_v5/CHANGELOG.md`。
- 发布提交：`5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`；固定 tag 的目录、SKILL 和示例 SVG 匿名 HTTP 200；本轮轨迹 18/18 可用。
- dry-run：通过；bundle SHA-256 `d7ef3946d1d7f2a116d0af175900c97be8b769da288aeeb30bfada7e03466bff`，393,812 bytes。
- 正式提交：attempt `152667`，job `122909`；bundle `work/playground-arm-v5-formal.zip`，393,812 bytes，77 entries；SHA-256 `008d46c3e0ff26ffa7cf2efe2311c73dee4028adc7152438264f04fbe972f87a`。
- 结果：**70.0/100**，相对 v3 冠军 71.0 回退 1.0；配额 **5/5**。这是最后一次提交；v3 保持冠军记录，不再创建本题新 attempt。
