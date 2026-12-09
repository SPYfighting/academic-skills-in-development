---
name: research-data-visualization
description: "Turn discovered CSV/TSV/Excel/JSON/SQLite research data into auditable statistical figures with deterministic chart selection, explicit cleaning, units/error/n labels, editable SVG, vector PDF, 300 dpi PNG, exact-size multi-panel composition, rendered visual QA, and output-contract-aware result.json. Use for research plotting tasks where every mark must trace to source data; not for decorative illustration, image beautification, or inventing missing scientific facts."
---

# Research data visualization

把一张科研图做成可复跑的证据链：发现真实 schema → 记录清洗 → 按数据类型与分析目的选图 → 计算并标注 → 导出可编辑 SVG/PDF/PNG → 回算 QA → 写完整 `result.json`。

## 运行契约

评测环境会把本 Skill 安装到 `/skills/weekly-skill`。原始输入是 `/input/case.json` 与 `/input/task.md`，材料文件也在 `/input` 下。工作目录用 `/app/work`，最终产物用 `/app/output`。

```bash
python /skills/weekly-skill/scripts/run.py all --input /input --work /app/work --output /app/output
```

`all` 是唯一必需入口：它自动发现数据、编译任务/图契约、渲染独立图与多面板复合图、导出、回算 QA，并保存 partial 结果。`discover` 与 `contract` 只是可选诊断命令，不是执行前提。不要先写自己的绘图代码；先运行 `all`，再根据真实产物修正 `/app/work/plan.json` 并重跑。

## 工作流

1. **执行**：首先运行 `all`。Runner 会自动完成发现、契约编译、统计、独立图、复合图、导出与 QA。
2. **读题**：以 `task.md` 为最高任务依据，回读 `case.json` 的约束。记录核心问题、单位、比较关系、时间顺序、显著性、目标宽度和审稿风险。
3. **图契约**：读取 `figure_contract.json`，确认核心问题、每个面板的唯一证据、hero panel、目标尺寸与风险。不得把描述性统计改写成因果结论。
4. **计划**：默认计划不表达任务时，写 `plan.json`（含可选 `figure_contract`），字段见 `references/plan-schema.md`；显式 plan 保留，冲突由 QA 报告。
5. **视觉验收**：打开 `/app/output/visual_qa/page-1.png`，逐面板检查实际印刷尺寸下的字号、遮挡、图例、面板顺序、误差/n 标注和截断。无法查看时在最终说明中写 `visual review not performed`，不得声称视觉通过。
6. **修正**：required QA 失败或视觉缺陷未解决时，只修正 plan/布局/标签后重跑 `all`；不要手工编辑生成图。
7. **交付**：确认 `result.json` 含 `case_id` 和 `output_contract` 全部字段，复合图、独立图、图注、代码、raw snapshot、清洗记录、契约与 QA 均存在。

## 自动选型规则

- 连续变量关系 → 散点；有序时间 → 折线；分组摘要 → 零基线柱图；分布 → 箱线/直方图；多变量相关 → 热图；纯分类 → 计数柱图。
- 饼图一律拒绝并改为柱图；无序分类不画折线；柱图基线为零；对数轴仅在数据全为正且任务明确要求时使用。
- 颜色使用 Okabe-Ito 色盲友好 palette，并用 hatch、marker 或 linestyle 做冗余编码。
- 默认字体不小于 7 pt；SVG 保留 live text；PDF 使用 Type 42 字体；PNG 默认 300 dpi。
- 单图默认 89 mm，多面板默认 183 mm；使用 constrained layout，不用 `bbox_inches='tight'` 改变物理尺寸。
- 多面板必须有 A/B/C 标签、唯一证据角色和反冗余检查；密集热图在 >10 变量时省略单元格数字，保留颜色与标签。
- 柱图默认均值 ± SD，并标 n；plan 可明确改为 SEM、95% CI 或 none。不要自行把 SD 写成 SEM/CI。
- 显著性只在任务文本或 plan 明确给出检验时计算；默认不添加 p 值或星号。
- 单位只从字段名、任务文本或 plan 的明确表述获取；编译器不跨列推断。

## 输入支持

- CSV/TSV/TXT：自动尝试 UTF-8、GB18030、UTF-16 与常见分隔符。
- JSON/JSONL：数组、`data`/`records`/`rows`/`items` 容器。
- Excel：读取所有 sheet；需要平台提供 `openpyxl` 或相应引擎。
- SQLite：只读枚举表并查询，记录实际 SQL；不修改源数据库。
- 单表最多读取 200,000 行；超限会记录 truncated，不静默当作全量。

## 输出

| 文件 | 内容 |
|-|-|
| `result.json` | `case_id`、status、summary、charts、statistics、sources、changes、QA、uncertainties，以及 `output_contract` 全部字段 |
| `figure.svg` / `figure.pdf` / `figure.png` | 主图：单图或多面板复合图，精确物理尺寸 |
| `figures/*` | 每个独立面板的 SVG/PDF/PNG、数据与统计 |
| `figure_contract.json` | 核心问题、面板证据、目标尺寸、统计口径与审稿风险 |
| `visual_qa/page-1.png` | 从最终 PDF 渲染的视觉检查页；Agent 必须查看 |
| `raw/` | 实际使用源文件的快照与哈希清单（单文件 ≤20MB） |
| `accessibility.json` | palette 对白底对比度与灰度筛查 |
| `captions.md` | 每图独立图注，含 n、误差定义、统计与限制 |
| `analysis.json` | plan、来源、清洗、统计、选图理由与不确定性 |
| `contract_report.json` | 任务语义、单位、误差、显著性、图型与输出契约覆盖率 |
| `changes.json` | 每次过滤、类型转换、缺失行剔除、宽表转长表等真实记录 |
| `qa.json` | 数据回算、源哈希、raw snapshot、SVG 活文本、PDF 字体/物理宽度、PNG DPI、layout bbox、契约与 palette 检查 |
| `code/` | 本次实际运行的 Python 源码 |
| `environment.json` / `run.log` | 实际版本、平台、命令式日志与错误 |

## 不可违反

1. 不发明数据、单位、样本量、显著性、软件状态或分数。
2. 不静默插补；缺失行剔除、重复行处理、异常值处理都写入 `changes.json`。
3. 每个图都能回到源文件、表/字段、哈希与实际绘图数据。
4. 部分结果必须标记 `partial` 并说明限制；不能把 render pending 或失败写成可见/成功。
5. 不提交预制正式案例答案；本 Skill 必须在评测案例上实际运行。
6. 资源限制：最多 50 个 UTF-8 文本文件、单文件 500KB、总计 2MB、无符号链接。

## 失败处理

| 情况 | 动作 |
|-|-|
| 没有可读表 | 写 partial `result.json`，列出文件与加载错误；不造图 |
| 列不存在 | 修正 plan；Runner 记录错误并继续其他图 |
| 全部缺失/无有效行 | 不画空图；记录 excluded rows 与原因 |
| 类别过多 | 显示前 30 类并记录 truncation；建议分面或重新分组 |
| 中文字体缺失 | 记录字体回退与 glyph 风险；检查 PDF/PNG |
| PDF/PNG 导出失败 | 保留已成功格式，写 partial 与真实错误 |
| 无法查看 visual_qa PNG | 记录 `visual review not performed`；程序化 QA 通过也不等于视觉通过 |
| 原始源文件 >20MB | 不复制快照，记录 skipped_large 与原因；仍保留哈希和图表数据 |
| `output_contract` 字段无法填充 | 字段置 null，写入 uncertainties，status=partial |
| SQLite 查询失败 | 记录表名与错误；不修改数据库 |

## 示例与扩展

- 最小示例：`examples/minimal_case/`；契约示例：`examples/contract_case/`。两者都明确是合成示例，不是正式测试答案。
- Plan 字段：`references/plan-schema.md`。
- 契约编译：`references/contract-compiler.md`。
- 选型与编码理由：`references/chart-selection.md`。
- 验收清单：`references/qa-checklist.md`。
- 渲染后视觉检查：`references/visual-qa.md`。
