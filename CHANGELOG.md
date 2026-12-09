# 版本与比赛记录

## faithful-rewrite v1.3.0 重提 — 2026-12-09

- 第四次 attempt `151064` 未获评分；Harbor verifier 返回码 125，日志显示 sandbox `ConnectRefused`。该失败没有提供内容层反馈。
- 本轮固定 Skill commit `8c60103`、原输出包与真实轨迹，只重建 attempt，以单独验证评测链是否恢复。
- 第五次 attempt：`151822`，worker job `122073`；提交时间 `2026-12-09T07:14:43Z`，初始状态 `queued / awaiting_receipt`；最新 CLI 查询显示 `received / evaluating`，尚无分数。
- Bundle SHA-256 仍为 `fb802956d02b9949e388184fd0612fecd1b2de888c926d7ece1ef625c664e132`；native trace SHA-256 `b225768326bf6231d9d4a83b140f7c741f28e912bc7e585cd94b86a50b1c923c`。
- API 配额快照为 `used=4/5`、`countsTowardQuota=false`、`admitted=true`。按赛事页面规则保守处理，不再安排新 attempt。
- 本轮未修改 Skill，不能据此主张内容分数提升；收到有效评分后再依据结果决定内容优化方向。

本仓库记录 Bohrium Playground 挑战 `challenge-98e5a474`（Creating and Editing Scientific Diagrams）的五轮提交。分数是 Harbor worker 的 `harbor_reward`，不是最终评奖分；GitHub 附加分另按题面由主办方确认。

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
