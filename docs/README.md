# 科研示意图生成与编辑 / Source-Bound Schematic

本页是 Bohrium Playground 挑战 **Creating and Editing Scientific Diagrams**（`challenge-98e5a474`）的评审入口。

- 最佳提交：attempt **150305**，Harbor **69 / 100**
- 最佳技能版本：`44648ad`（v3）
- 作品目录：[`skills/source-bound-schematic/`](../skills/source-bound-schematic/)
- 提交记录：[`submissions/2026-12-bohrium-academic-efficiency/scientific-diagram/`](../submissions/2026-12-bohrium-academic-efficiency/scientific-diagram/)

![示例图](example.png)

> 示例为合成案例，用于展示接口和输出形态，不是平台正式测试案例，也不代表生物学结论。

## 它解决什么问题

科研示意图常见的问题不是“画得不好看”，而是：

- 实体画错：抑制画成激活、上下游颠倒、包含关系画成并列；
- 图里出现来源材料没有支持的基因名、浓度、时间点或单位；
- 图例、颜色、坐标与数据表对不上；
- 只有位图，文字不可选、图层不可拆，改一个标签就要整张重画；
- 导出件在字体、分辨率、线宽、色彩空间上不满足期刊要求。

`source-bound-schematic` 把任务拆成一条可复核的链路：

```text
材料 → 实体/关系/数据与证据 → 可审阅 spec → 可编辑 SVG → PDF/PNG → QA/result.json
```

## 快速开始

技能入口是 [`SKILL.md`](../skills/source-bound-schematic/SKILL.md)。执行时通常有：

```bash
python scripts/run.py discover --input /input --work /app/work
python scripts/run.py autospec  --input /input --work /app/work
python scripts/run.py render   --spec /app/work/spec.json --input /input \
  --work /app/work --output /app/output
```

`autospec` 只生成 `spec.auto.json` 草稿；必须对照来源材料审阅后，再作为 `spec.json` 渲染。若 Agent 来不及完成审阅，`run.py all` 会自动用草稿产出一个 `partial` 结果，不会静默失败。

## 输出

| 文件 | 作用 |
|-|-|
| `figure.svg` | 分层、可编辑、文字为 `<text>` 的源文件 |
| `figure.pdf` | 矢量导出；字体嵌入由渲染器保证 |
| `figure.png` | 300 dpi 预览 |
| `evidence.json` | 实体/关系/数据 → 来源、定位、引文的映射 |
| `changes.json` | 源文件保留式编辑的逐项修改记录 |
| `qa.json` | 结构、遮挡、图例、数据契约、导出检查 |
| `result.json` | `case_id`、状态、产物、证据、检查、不确定性和 `output_contract` 字段 |

## 方法链路

完整说明见 [`architecture.md`](architecture.md)。

```text
discover → spec / autospec → render 或 svg_inventory + editplan
        → SVG/PDF/PNG → QA → result.json
```

关键设计：

- **证据先行**：每个实体、关系和数据面板都引用 `EV*`；每条证据带 source、locator、quote。
- **关系语法**：激活=箭头，抑制=T 形端，结合=端点小圆，包含=虚线包围，转运=虚线箭头。
- **源文件保留式编辑**：先给 SVG 文字/路径分配稳定 id，再按“替换文字 / 反转箭头 / 移动元素”等操作修改，并写 `changes.json`。
- **数据图**：只画来源表中实际存在的值；支持误差列、单位、多表和误差线。
- **中文排版**：CJK 换行、字体回退、希腊字母。
- **导出回退**：cairosvg → rsvg-convert → Chromium → Inkscape → LibreOffice → svglib/reportlab。
- **PDF→SVG / Office→PDF→SVG**：让已有的 PDF/PPTX 源文件也能进入编辑链路。

## 源文件保留式编辑示例

![源文件保留式编辑示例](source-preserving-edit.png)

示例操作（完整记录见 [`source-preserving-edit-changes.json`](source-preserving-edit-changes.json)）：

1. 将 `TNF` 替换为 `TNF-alpha`；
2. 反转 `LPS → TLR4` 的箭头；
3. 保持其他图元、文字和布局不变；
4. 重新导出 SVG/PDF/PNG，并在 `changes.json` 中记录每条操作的成功/失败。

## 证据与 QA

- `evidence.json` 把每个实体、关系和数据面板映射到来源记录。
- `qa.json` 检查：SVG 可解析、文字可编辑、无整图位图、节点不重叠、文字不溢出、图例覆盖类型、箭头标记存在、数据长度/误差长度一致、比例尺存在、PDF 有可提取文字、PNG 非空。
- `result.json` 的 `status` 只有实际检查通过且无未解决不确定性时才是 `success`；否则为 `partial`，并列出限制。

## 版本与分数

| 轮次 | attempt | 版本重点 | Harbor 分数 |
|---|---|---|---|
| 1 | `149972` | 基础 Skill、SVG/PDF/PNG、证据表、QA | 53 |
| 2 | `149981` | 自动草稿、误差线、中文排版、无 spec 兜底 | 65 |
| 3 | `150305` | SVG 元素清单、文字替换/箭头反转、PDF→SVG、多表、跨文件实体合并 | **69（最佳）** |
| 4 | `150307` | CSV 误差列、单位、多 CSV 数据面板、data 契约 | 59 |
| 5 | `150310` | 比例尺、PPTX/DOCX/XLSX→PDF→SVG | 64.67 |

v4/v5 的分数低于 v3，说明继续堆启发式功能并不一定提升隐藏案例表现。版本演进和复盘见 [`../CHANGELOG.md`](../CHANGELOG.md)。

## GitHub 附加分说明

题面写明：

> GitHub 公开作品链接为额外附加分，最高加 5 分。

最佳提交 v3 的 `GITHUB_URL.txt` 指向：

```text
https://github.com/SPYfighting/academic-skills-in-development/tree/44648ad/skills/source-bound-schematic
```

- 仓库是 public；
- 该链接无需登录可访问；
- 该 commit 下包含 `SKILL.md`、`scripts/`、`references/`、`examples/`、`templates/`、`NOTICE.md`。

平台显示的 69 是 Harbor worker 的 `harbor_reward`；GitHub 附加分没有出现在 Harbor scorecard 中，按题面应由主办方在最终有效分/评奖阶段确认是否另加。若计入，69 + 5 = 74 可达 70 分门槛；最终以主办方口径为准。

## 适用边界

- 隐藏案例和正式测试输出不公开；本仓库只提供可运行的技能和合成示例。
- 自动抽取是草稿，不是科学判断；未能从材料确认的实体/关系/数值必须标注不确定性。
- 不把位图里的数值当作实验测量；不凭标题或领域标签补造数据。
- 没有 Illustrator/VTracer 依赖；Adobe Illustrator 原生适配属于另一条本地工作流，不在此 Harbor Skill 的运行时内。

## 文件结构

```text
skills/source-bound-schematic/
├── SKILL.md                 Agent 入口与工作流
├── scripts/                 discover / autospec / render / chart / export / qa / svg edit
├── references/              spec 格式、图语法、QA 清单
├── templates/               spec 模板
├── examples/minimal_case/   合成示例（case.json、spec.json、SVG）
├── NOTICE.md                来源与许可
└── README.md                本技能在 GitHub 上的入口
docs/                        评审说明、架构图、示例图
CHANGELOG.md                 版本、attempt、分数与复盘
```


## Research data visualization

评审说明：[research-data-visualization.md](research-data-visualization.md)。

`skills/research-data-visualization/` is the deterministic baseline for `challenge-9562cc8d`. It discovers the actual tabular schema, records cleaning, selects charts from data type and task keywords, computes statistics, exports editable SVG/PDF/300-dpi PNG, recomputes QA from source, and fills the case output contract.

Local validation used UCI Iris CSV, UCI Wine SQLite, a Chinese long-table case with missing/duplicate records, and a wide time-series case. Hidden Harbor results are recorded only after scoring.
