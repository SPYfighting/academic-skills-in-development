# 首次提交方案地图：证据保留型汇聚表清洗

日期：2026-12-09。本文是首次提交前的本地方案选择记录，不是平台评分结果。

## 1. 题面与 revision2 约束

- 输入是**已发表汇聚表转录**及显式注入的存储/编码故障，不是原始实验；数据字典、逐指标单位/QC 规则和 cleaning workorder 是执行依据。
- 不能由样本分布反推总体统计，不能均值/中位数/插值填补缺失或无效源值，不能把真值 0 当作缺失。
- 运行时不存在可依赖的 `quality-gold.md`；隐藏来源与故障溯源仅供评分，作品必须读取真实 case、字典和工单。
- 必须发现 `case_id` 与嵌套 `output_contract`，在 `/app/output/result.json` 保留全部原始契约字段；无依据字段置空并标为部分完成，不能编造。
- 核心验收链：输入快照/哈希 → 字段规则 → 原值—动作—结果台账 → 清洗表/行谱系 → 从清洗表与台账回算的质量报告 → QA/人工确认。
- 固定 3 案例、3 次重复；单次执行 900 秒、64 次模型请求。提交只含 UTF-8 文本，≤50 文件、单文件 ≤500KB、总计 ≤2MB、无符号链接。

## 2. 开源项目阅读记录

### pandas 2.2.3

- 项目：https://github.com/pandas-dev/pandas
- 已确认版本：https://github.com/pandas-dev/pandas/releases/tag/v2.2.3 （发布页明确为 2.2.3，支持 Python 3.9+）；未确认、因此不记录 commit。
- 许可证：BSD 3-Clause，固定版本文本：https://github.com/pandas-dev/pandas/blob/v2.2.3/LICENSE
- 实际阅读：
  - `DataFrame.duplicated(subset, keep)` 文档：https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.DataFrame.duplicated.html 。可复用思想是显式子集主键与 first/last 保留语义；默认整行去重不等于真实主键去重。
  - `to_numeric` 文档：https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.to_numeric.html 。文档明确大整数/高精度转换可能损失精度，因此本题不把 float 作为单位换算证据链。
- 适用借鉴：表格 schema、显式重复键、转换失败诊断。未复制源码；基线也不引入 pandas 依赖。
- 不可直接采用：`errors="coerce"` 若脱离字典会混淆缺失原因；浮点/downcast 可能静默丢精度；库本身不知道逐指标工单、冲突人工确认和本题输出契约。

### OpenRefine 3.8.7

- 项目：https://github.com/OpenRefine/OpenRefine
- 已确认版本：https://github.com/OpenRefine/OpenRefine/releases/tag/3.8.7 ；未确认、因此不记录 commit。
- 许可证：BSD 3-Clause，固定版本文本：https://github.com/OpenRefine/OpenRefine/blob/3.8.7/LICENSE.txt
- 实际阅读：
  - 聚类方法：https://openrefine.org/docs/technical-reference/clustering-in-depth 。文档明确聚类只做句法层相似性，不能完成语义对齐；因此不能仅凭相似字符串自动合并样品或指标。
  - facets：https://openrefine.org/docs/manual/facets 。可借鉴先分面检查缺失、文本和数值模式，再执行可追踪操作的人机协同思路。
- 适用借鉴：交互式人工复核、候选簇而非自动语义结论、操作历史。
- 不可直接采用：GUI/ Java 服务增加 900 秒 harness 的部署和确定性风险；模糊聚类可能误并不同批次，且不能代替数据字典与逐指标 QC。

## 3. 方案族比较（内部启发式评分，不是平台得分）

评分为 1–5，权重对应本题实际效果 40%、可靠体验 10%、创新/一致性 25%、运行/生态效率 25% 的本地合并视图；只用于选择基线。

| 方案族 | 规则/证据正确性 | 确定性/部署 | 台账与报告一致性 | 复用效率 | 加权判断 |
|---|---:|---:|---:|---:|---|
| A. 工单驱动 + Python 标准库 + Decimal（选定） | 5 | 5 | 5 | 4 | 最匹配 revision2；严格配置、无第三方安装、字节级可复跑 |
| B. pandas 通用清洗流水线 | 4 | 4 | 3 | 5 | 开发快、表格生态强；须另加 Decimal、逐单元格证据与契约层 |
| C. OpenRefine 交互清洗/聚类 | 3 | 2 | 3 | 2 | 适合人工探索，不适合无人值守固定 harness；相似簇不能自动语义合并 |
| D. 自由 Agent 逐案写脚本 | 2 | 2 | 1 | 1 | 灵活但最容易跳过字典、均值填补、报告数与结果表脱节 |

### 主要失败模式与对策

| 失败模式 | 后果 | 基线对策 |
|---|---|---|
| 把候选表模板当已确认规则 | 误清洗字典表或猜字段语义 | 模板全部标 `REVIEW_REQUIRED`；Agent 必须读真实 task/字典/工单后再执行 |
| 自动修复乱码或猜测单位 | 不可逆语义改变 | 只允许 `header_map`、`encoding_map`、`unit.aliases` 的显式映射；未知单位置空并人工确认 |
| 浮点换算或静默 downcast | 精度不可复核 | Decimal 字符串运算；仅工单明确时舍入；台账保存原值和结果 |
| 将 sentinel、0、未检测混同 | 科学口径错误 | sentinel 字典驱动；0 正常通过 QC；缺失/无效均不填补 |
| 只按整行或模糊相似去重 | 漏掉近重复或误删不同批次 | 仅声明的真实键；精确重复可按工单删除；同键冲突默认全部保留并复核 |
| 质量报告沿用运行中口述数字 | 报告与结果不一致 | 写出清洗 CSV 后重新读取，结合最终台账回算；QA 再核对行数、空值和最终单元格 |
| 契约字段缺失时编答案 | 虚假完成 | 常见产物只作路径映射；其余字段由本轮真实结果填写，否则 null + partial |
| 源文件被覆盖 | 无法回退 | 只读输入、work 中快照和 SHA-256，结束后再次校验输入未变 |

## 4. 选定架构与边界

采用方案 A：`discover.py` 只读发现 case/output_contract、文件哈希、编码、分隔符和候选表；Agent 将真实字典与工单编译成 `cleaning_plan.json`；`clean.py` 执行显式表头/文本编码映射、字段语义、sentinel、Decimal 单位换算、逐键 QC、真实键重复处理，生成清洗 CSV、JSON/CSV 台账、行谱系、人工复核、回算质量报告、QA 和契约完整的结果 JSON。

边界：首版直接执行 CSV/TSV；PDF/Office 需先由 harness 工具真实提取并经 Agent 核对为 CSV，JSON/SQLite、跨表模糊实体对齐、统计建模、自动异常分布判据和自动填补不在首版执行器内。结构验证通过不等于科学判断已获人工批准。

## 5. 首次提交假设卡

- 基线版本：`research-cleaning-v1.0.0` 本地新 Skill；无已确认 commit，不虚构。
- 本次只验证一个变量：**真实工单驱动的保守执行器**相对自由清洗是否提高字段口径和证据一致性。
- 对应评分点：任务完成度/正确性/可核验性、质量增益、报告一致性、异常处理与复用资源。
- 预期可检验行为：合成案例中 11 行变 10 行；1 个精确重复删除；sentinel、QC 非法值、未知单位、非法数值保持空且不填补；1.2 mmol/L 精确转为 21.6 mg/dL；真值 0 保留；同键冲突两行保留；契约字段齐全；4 组人工确认；QA 通过；重复运行产物哈希一致。
- 验证命令：`python3 -B outputs/submission/tests/test_pipeline.py`，并运行静态包校验；不创建平台提交、不 dry-run、不 push。
- 失败判据：任何缺失值被估算、0 被清除、单位结果错误、冲突被自动删除、报告行数不符、契约字段缺漏、重复运行字节不一致。
- 主要风险：隐藏工单 schema 与示例不同；候选表角色需 Agent 正确映射；复杂嵌套 output_contract 的任意科学字段无法自动填写。
- 回滚条件与基线：若自动映射造成误改，回到“仅显式字段映射、无自动单位/重复动作”的更小核心；不通过添加统计建模或模糊匹配掩盖失败。若本地上述断言失败，不进入平台提交。
- 次数策略：按 5 次保守规划；第 1 次基线，第 2–3 次单变量探索，第 4 次定向优化，第 5 次稳定性收尾。每次看到反馈后再改；本轮不消耗次数。

## 6. 本地实测记录

- `discover.py`：最终复跑发现 6 个输入文件、1 个候选表、`/output_contract`，无错误。
- `clean.py`：真实合成运行返回 `partial`（异常需复核是预期行为），1 个来源、4 组人工确认、契约未决字段为 0、QA=true。
- `python3 -B outputs/submission/tests/test_pipeline.py`：3 个端到端测试全部通过，覆盖发现、清洗证据/不填补、重复运行字节确定性。
- 实际运行产物保留在 `work/example_output/`，不是提交包内的正式答案。
