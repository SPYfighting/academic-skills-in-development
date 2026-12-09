# 版本与比赛记录

本仓库记录 Bohrium Playground 比赛技能的版本、提交与复盘。分数是 Harbor worker 的 `harbor_reward`，不是最终评奖分；GitHub 附加分另按题面由主办方确认。

## research-data-visualization v4 — 2026-12-09

- 基线：v3 attempt `151084` 得分 71.0/100，v1/v2 为 68.3333；公开反馈均提示继续提高完整性与严谨性，没有分项得分。
- 单一改动：当任务明确要求分类计数或频数时，自动选择分类计数图，并抑制把同一任务误解为数值均值比较的柱图。
- 依据：题面将图表选择按数据结构和分析目的评分；`chart-selection.md` 已要求纯分类计数使用计数柱图，但自动规划器过去只在没有数值列且没有显式图型时才覆盖该情形。
- 本地验证：纯分类计数冒烟通过；完整 v3 回归集在隔离副本通过，含中文长表、Iris、Wine SQLite、宽表、格式发现、契约语义、v3 双面板、显著性、损坏 plan 与无数据降级。
- 正式提交：attempt `151815`，worker job `122066`；初始状态为 `submitted / queued`，最新 CLI 查询显示 `received / evaluating`，尚无分数且 `workerReceivedAt` 仍为空。
- Bundle：3,966,325 bytes；SHA-256 `4263838e13cd364761c89636057f1c2ad5863564f4fad77170946a22d5ea03fd`；与通过 dry-run 的正式包一致。
- 配额：页面口径已用 4/5 次。分数和 Harbor 反馈待评分，不把排队状态表述为已完成评分。

## research-data-visualization v3 — 2026-12-08

- Baseline：v1/v2 均 68.3333；v2 零提升
- Attempt：`151084`（scored / partial；job `121335`）
- 单一变量：科学图契约 + 多面板反冗余 + 精确尺寸导出 + 渲染后视觉 QA
- 新增：`figure_contract.json`、89/183 mm 精确画布、多面板复合图、raw snapshot、palette contrast/grayscale screen、PDF→PNG visual QA、layout bbox 检查
- 调用简化：唯一必需入口 `all`；`contract` 仅诊断且不阻断
- 本地验证：v1/v2 全回归通过；v3-design 37/37；Iris 36/36；Wine 37/37；所有复合图 PDF 物理宽度与 300 dpi PNG 通过
- 开源参考：K-Dense `06ce43d`、academic-figure-skill `1df994`、agent-lab `34133b`、claude-code-templates `ac80012`；仅借鉴设计，不复制源码
- 结果：**71.0 / 100，delta +2.6667**；v3 成为当前最佳，科学图契约/多面板/视觉 QA 形成正向增益
- Bundle SHA-256：`0b7e236ea9b8b5783ed3b9f36920648e5cc44fdf555cebd6c74ba8aeef718255`；配额 3/5

## research-data-visualization v2 — 2026-12-08

- Baseline：v1 attempt `150524`，68.3333 / 100
- Attempt：`150671`（scored / partial；job `120935`）
- 单一变量：契约驱动执行；新增 `contract` 子命令、`contract_report.json`、任务语义/输出契约覆盖 QA、类型感知 result 映射
- 明确提取：图型、列名、单位、SD/SEM/95% CI、显著性、对数轴、面板与 JSON Schema 字段；不推断未陈述事实
- 本地验证：v1 全部回归通过；新增契约语义案例 18/18；显式 plan 冲突保留并报告 warning
- 结果：**68.3333 / 100，delta 0.0**；摘要与 v1 相同，契约驱动执行未带来可测量增益
- Bundle SHA-256：`dc2865a782673400ab5709df8edae4c11d603e4425bbec755ee28d3142ed9d26`；配额 2/5

## research-data-visualization v1 — 2026-12-08

- Challenge：`challenge-9562cc8d` / `ARMI:2611.000056v1`
- Attempt：`150524`（scored / partial；job `120793`）
- 变更：新增确定性 Runner；支持 CSV/TSV/JSON/JSONL/Excel/SQLite、长表/宽表、自动选型、显式清洗、统计与显著性、SVG/PDF/PNG、数据回算 QA、`output_contract` 填充
- 本地验证：中文合成长表 21/21、Iris CSV 20/20、Wine SQLite 21/21、宽表时间序列 13/13
- 结果：**68.3333 / 100**；摘要为 “Solid — refine for a more complete and rigorous solution.”；无执行错误
- Bundle SHA-256：`6fb0becdfb61026a200b4f0cf5b6247461d93c06aa506c1c724da798520b9d34`；配额 1/5

## v5 — 2026-12-08

- attempt：`150310`
- 分数：**64.67 / 100**
- 变更：比例尺识别/绘制、比例尺 QA、PPTX/DOCX/XLSX→PDF→SVG 转换链
- 结果：低于 v3；新增能力未转化为隐藏案例增益

## v4 — 2026-12-08

- attempt：`150307`
- 分数：**59 / 100**
- 变更：CSV 误差列（`_sd`/`_sem`/`_err`）、单位提取、多 CSV 数据面板、data 契约 QA、结构化 data 摘要
- 结果：明显低于 v3；误差列/任务关键词/多面板启发式可能扰动了隐藏案例输出

## v3 — 2026-12-08（最佳）

- attempt：`150305`
- 分数：**69 / 100**
- 变更：SVG 元素清单、文字替换/箭头反转/移动、PDF→SVG、多表、跨文件实体合并
- 结果：五轮最佳，距 70 分门槛 1 分
- 提交链接：https://github.com/SPYfighting/academic-skills-in-development/tree/44648ad/skills/source-bound-schematic

## v2 — 2026-12-07

- attempt：`149981`
- 分数：**65 / 100**
- 变更：`autospec` 自动草稿、无 spec 时的 partial 兜底、误差线、中文换行/CJK 字体回退
- 结果：较 v1 +12，Harbor 摘要从“partial credit”变为“Solid — refine…”

## v1 — 2026-12-07

- attempt：`149972`
- 分数：**53 / 100**
- 内容：基础 SVG/PDF/PNG 渲染、证据表、QA、Harbor 提交链路

## 复盘

1. **v3 是最佳基线。** 源文件保留式编辑、PDF→SVG、多表与跨文件实体合并带来了最大增益。
2. **v4/v5 出现负收益。** 继续叠加误差列、任务关键词、比例尺、Office 转换等启发式，改变了自动草稿的行为，但隐藏案例分数下降。
3. **下一版应从 v3 最小改动。** 不建议从 v5 继续堆功能；应先确认配额，再只做低风险的证据/完整性改进。
4. **分数口径。** 平台显示的 69 是 Harbor 主评分；题面的 GitHub 公开链接附加分最高 5 分，若计入有效得分，69 + 5 = 74，最终以主办方口径为准。
5. **流程教训。** v3 出分后应先分析再提交；v4/v5 在未看到 v3 反馈前连续提交，导致后两轮无法做定向改进。后续有限次数题必须串行迭代：一次只提交一个版本，拿到分数和摘要后再改下一个变量。
6. **配额。** 12 月赛页面写“每题每人 5 次机会”；本题已提交 5 次。API 记录显示 `countsTowardQuota: false`，与页面规则不一致，需向主办方确认第 6 次是否允许。
