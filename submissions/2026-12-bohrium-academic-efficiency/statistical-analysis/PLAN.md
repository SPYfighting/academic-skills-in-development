# 首次提交基线：方案地图与假设卡

日期：2026-12-09。范围仅限本题；未创建平台提交、未执行 git push、未修改其他题目。

## 1. 已核对的题目事实与契约

- 根目录 `AGENTS.md` 已完整阅读；本题未发现有子目录 `AGENTS.md`。
- 用户所述根级 `challenge.json` 实际不存在，真实文件为 `resources/challenge.json`，已完整读取；同时读取 `resources/task.md`、`resources/config.json` 和题目 `README.md`。
- challenge id：`challenge-c0e1e220`；ARMI：`ARMI:2611.000144v1`；评分策略 `harbor_external_verifier`。本次只做基线，不调用提交接口或 CLI submit。
- 运行时真实输入为 `/input/case.json` 与 `task.md`，必须从 case 内发现真实 `output_contract`，保留 `case_id` 与全部原始字段；中间文件在 `/app/work`，最终结果在 `/app/output/result.json`。
- 资源名包括 `synthetic-public-interface`、`output-contract`、`scientific-python`、`SQLite`。题面注明修复后的授权案例版本含 Concrete(1030)、明确 bezdek source variant 的 Iris(150)、Wine(178) 和真实 SQLite 数据库；这些只是数据版本事实，不是分析答案，也不能据数据集名称推断设计。
- 资源约束：至多 50 个 UTF-8 文本文件、单文件至多 500KB、总计至多 2MB、无符号链接；运行预算 64 次模型请求、900 秒、每次响应含推理 16384 tokens。正式固定案例、白板与对照由平台提供，本基线不提交预写答案。
- 提交清单：`SKILL.md` 合法 name/description YAML frontmatter、脚本与规则、使用说明、最小合成示例、`SUBMISSION.md` 三个指定标题、`NOTICE.md`、`LICENSE`、`GITHUB_URL.txt`。

## 2. 开源项目/文档阅读记录

以下页面于 2026-12-09 实际读取；版本仅记录已确认的文档或许可证标签，不推断未确认的 commit。本地实际执行版本与文档版本分开记录。

| 项目 | 实际阅读 URL | 已确认版本与许可证 | 可复用思路及边界 |
|---|---|---|---|
| SciPy | https://docs.scipy.org/doc/scipy-1.16.1/reference/generated/scipy.stats.ttest_ind.html | 文档 1.16.1；BSD 3-Clause 许可证：https://raw.githubusercontent.com/scipy/scipy/v1.16.1/LICENSE.txt | 确认 `equal_var=False` 为 Welch 及均值差 CI；调用库，不复制源码。 |
| SciPy | https://docs.scipy.org/doc/scipy-1.16.2/reference/generated/scipy.stats.mannwhitneyu.html | 文档 1.16.2；同一项目 BSD 3-Clause | 确认独立样本范围、auto/exact/asymptotic 与 ties 注意事项；配对数据不能误用。 |
| statsmodels | https://www.statsmodels.org/v0.14.6/generated/statsmodels.stats.multicomp.pairwise_tukeyhsd.html | 文档 0.14.6；BSD 3-Clause：https://raw.githubusercontent.com/statsmodels/statsmodels/v0.14.6/LICENSE.txt | Tukey 同时给出校正 p 和置信区间；调用库，不复制源码。 |
| statsmodels | https://www.statsmodels.org/v0.14.6/generated/statsmodels.stats.multitest.multipletests.html | 文档 0.14.6；BSD 3-Clause | Holm 为 step-down Bonferroni；对整个预先声明的 pairwise family 校正。 |
| Pingouin | https://pingouin-stats.org/generated/pingouin.compute_esci.html | 文档页标示 0.7.0；检查 GPL-3.0 许可证文本：https://raw.githubusercontent.com/raphaelvallat/pingouin/v0.5.5/LICENSE | 作为高层效应量 CI API 方案族比较；确认 paired 参数不可忽略。不复制代码、不引入 GPL 依赖。 |

内部参考：只读了用户指定的另一题 v5 `scripts/discover.py`、`SKILL.md`、`scripts/run.py` 和统计指南，借鉴“先发现真实 case/output_contract、早存部分结果”的架构。本题统计内核与计划为新写，不做多步骤功能堆叠，未修改该目录。

## 3. 方案族比较

| 方案族 | 统计正确性/可核验性 | 依赖与风险 | 评分匹配 | 决策 |
|---|---|---|---|---|
| A. 显式设计计划 + SciPy/statsmodels 执行 + 独立 QA | 可锁定独立/配对、组数、对比方向、方法与单位；原始尺度估计、效应量、CI、校正和日志共同落盘 | 需要 Agent 正确审核计划；错误的设计映射不能被数值 QA 自动修复 | 覆盖实际效果、可靠体验、可复用性和创新中的设计感知 | **选为首次基线** |
| B. Pingouin 等高层一体化 API | pairwise/effect-size API 易用，开发量较低 | 额外 GPL 依赖；默认方法与返回口径更固化，真实 contract/SQLite/质量账目仍需自建 | 推断较快，但契约、可控降级和许可证边界不如 A | 不作为基线；后续只在有明确数值缺口时比较 |
| C. 纯提示词决策，让 Agent 临时写统计代码 | 灵活、依赖少 | 重复运行漂移、漏 CI/效应量、 silent method switching、回算困难 | 使用增益可能不稳定，可核验性弱 | 拒绝作为独立基线；提示词仅用于审核计划和解释 |

基线不是“最多功能”：只保留描述、组间/配对/分类、相关、按需图、SQLite 与契约 QA，围绕题面五个核心方向。

## 4. 评分覆盖与失败模式

| 评分维度 | 本基线对应证据 | 主要失败模式与防护 |
|---|---|---|
| 实际效果 40 | 清洗/质量账目、描述与推断、原始尺度和标准化效应 CI、代码/版本/hash/seed、报告与 QA | 错设计或单位：强制显式计划和 pending human；只给 p：结构化 estimate/effect/CI；数字错：独立 `verify.py` 回算。 |
| 使用增益 25 | Agent 按固定四步流程执行，减少临时选检验和漏报 | 只有文字自述不能证明增益；不宣称本地测试等于基础 Agent 对照，等待平台公平结果。 |
| 创新增益 15 | 设计卡片、任务方法优先的 auto 规则、估计—效应—解释绑定、单位不明降级 | 假设检验不能机械化：Shapiro/Levene 可用性与非参数 estimand 警告；不声称首创。 |
| 可靠体验 10 | 真实 case 发现、SQLite 只读、早存 partial、每分析隔离错误、零方差和小样本测试 | 大稀疏表无精确 Fisher、长表重复配对、查询失败、包版本差异：明确限制或保留失败，不硬算。 |
| 生态贡献 10 | 方法/计划文档、MIT LICENSE、NOTICE、最小合成例、单元与端到端测试 | 文档与实现漂移：以实际命令复跑；GitHub 链接须推送后另行匿名验证，本次不伪报有效。 |
| GitHub 附加最高 5 | 第一行写入指定分支目录 URL | 未 push 前不能确认目标公开可访问；本任务明确禁止 push，因此不声称已得分或已验证作品存在。 |

重点失败模式清单：

1. 数据集名称诱导错误分析：只信实际 task/dictionary/schema。
2. 独立与配对混淆、三组塞入双组：plan 的 design/group_count 强制审核，失败即 partial。
3. 缺失填零、重复静默删除、异常值自动排除：默认 report/flag，只有显式授权 exact drop 并写 ledger。
4. 按 Shapiro 机械换方法或追最小 p：任务方法优先；auto 规则固定并记录，pairwise family 预先定义。
5. Mann–Whitney/Kruskal 被写成均值/中位数检验：写 stochastic ordering 与形状限制。
6. 小样本/零方差产生 NaN/inf 后仍报完成：转 `limited`，p 和标准化效应为 null，保留观察差值与理由。
7. 多重比较只报 raw p：classic ANOVA 用 Tukey；其余 pairwise 用 Holm。
8. CI 被解释为个体范围或 p≥0.05 被写成等效：固定审慎解释规则。
9. SQLite 写入/查询失败被掩盖：read-only URI、SELECT/WITH 检查、实际 SQL 保存、阶段错误记录。
10. 输出契约靠别名误填：优先 `$analysis...` 显式引用；未解析 required 字段保持 null 并 pending，不编值。

## 5. 首次假设卡

- **基线版本/commit**：本地新 Skill v1；没有已确认的 git commit，禁止 push，因此不填写虚构 commit。
- **唯一核心假设**：与临时统计脚本相比，“显式设计计划 + 受约束统计内核 + 估计/效应/CI 绑定 + 独立 QA”能提高固定案例上的方法匹配、结果完整性和可核验性，同时降低 silent cleaning 与不诚实完成状态。
- **对应评分点**：实际效果 40、可靠体验 10、生态贡献 10；对使用/创新增益只提出待平台验证假设，不预填分数。
- **预期行为**：真实 case/output_contract 可发现；两组/多组/配对/分类方法与设计一致；报告含 n、单位、统计量、df、p、效应量及 CI；缺失/重复/异常有账；多重比较校正；单位不明/零方差诚实降级。
- **本地验证**：9 个统计单元测试；独立双组、多组、paired wide、paired long、分类、小样本零方差、SQLite 共 7 个 CLI 场景；最小契约例独立回算 Welch t/df/p/差值/CI。具体命令和结果在 `work/验证记录.md`。
- **失败判据**：契约字段丢失、验证数值不一致、paired/SQLite 无法运行、显式任务方法被 auto 覆盖、零方差仍给正常 p、outputs 含二进制/超限制。
- **主要风险**：隐藏 case 的字段语义或嵌套 contract 需要 Agent 映射；auto 规则不一定等于组织方金标准；bootstrap CI 与某些软件默认区间不同；QA 不能发现错误设计。
- **回滚/后续**：保留此本地 v1 作为回退基线。若平台反馈差，下一版只改一个可归因变量（例如契约映射或某一设计的效应区间），不堆叠无关功能。按题目 README 以 5 次保守规划，本次未消耗任何提交次数。
- **停止条件**：没有新的可检验假设或连续反馈无提升时，不继续自动扩展；最终保留最佳实测版本。
