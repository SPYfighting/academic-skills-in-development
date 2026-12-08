# 架构与设计取舍

## 数据流

```mermaid
flowchart LR
  A[/input/case.json + task.md/] --> B[discover]
  B --> C{来源类型}
  C -->|notes / tables / PDF text| D[autospec]
  C -->|SVG / PDF / Office figure| E[svg_inventory]
  D --> F[spec.json 人工审阅]
  E --> G[edit_plan.json]
  F --> H{generate or edit?}
  G --> H
  H -->|generate| I[render_svg + chart]
  H -->|edit| J[apply_edits]
  I --> K[export PDF/PNG]
  J --> K
  K --> L[QA]
  L --> M[result.json + evidence.json + changes.json]
```

## 阶段

### 1. `discover.py`

- 扫描 `/input`，列出文件、大小、类型；
- 读取 `case.json` 的 `case_id`、`output_contract`、约束；
- 对 Markdown/文本/CSV/PDF 生成有限预览；
- 对 PDF 用 `pdftotext` 按页切分，保留页码；
- 对图像只列文件并提示“不要从像素推断数值”。

### 2. `auto_spec.py`

- 从英文/中文句子抽取关系：activates / inhibits / binds / transports / phosphorylates 等；
- 从 CSV/TSV/XLSX 抽取分类列、数值列、误差列（`_sd`/`_sem`/`_err`）、单位；
- 合并跨文件重复实体；
- 生成 `spec.auto.json` 草稿，并强制写入“需要人工复核”的不确定性。

### 3. `svg_inventory.py` + `svg_edit_plan.py`

- 给来源 SVG 的文字、路径、线、多边形、组分配稳定 id；
- 记录文字坐标、箭头起止点、最近的节点标签；
- 把“replace X with Y”“reverse the arrow between A and B”“move X up 20”等任务描述转成编辑操作；
- 生成带 id 的 `source_with_ids.svg`，保证编辑能精确落到元素。

### 4. `render.py` + `chart.py`

- 分层自动布局：按关系 DAG 分层，抑制剂靠近靶点，组/区室画虚线包围；
- 节点形状：stimulus / receptor / protein / gene / cell / outcome / small_molecule；
- 关系语法：activation / inhibition / binding / contains / sequence / transport / modification / association；
- 图表：bar / grouped_bar / line / scatter，支持误差线、单位、多面板；
- 文字保持 `<text>`/`<tspan>`，不转轮廓；
- 比例尺单独绘制，标签是科学陈述，像素长度只是布局参数。

### 5. `export.py`

按可用性依次尝试：

- PDF：cairosvg → rsvg-convert → Chromium/Edge → Inkscape → LibreOffice → svglib+reportlab；
- PNG：cairosvg → rsvg-convert → Chromium screenshot → pdftoppm；
- PDF→SVG：pdftocairo → Inkscape → LibreOffice；
- Office→PDF：LibreOffice。

每次回退都写入 `run.log`，不静默替换。

### 6. `qa.py`

- SVG：可解析、文字可编辑、无整图位图、语义 id 完整、节点不重叠、文字不溢出；
- 数据：分类/系列/误差长度一致、轴标签存在；
- 图例：覆盖所有实体类型和关系类型；
- 导出：PDF 非空、页数、可提取文字、字体行；PNG 尺寸、非空；
- 比例尺：存在时检查数量。

## 关键取舍

### 为什么不用 Illustrator/VTracer 作为运行时

原 `scientific-illustrator-local` 的核心是 Adobe Illustrator + VTracer + OpenCV 的本地重建流水线，适合“栅格图→可编辑矢量”。Harbor 评测容器没有 Illustrator，也不适合依赖 VTracer 二进制。因此本技能重写为纯 Python/标准库优先的 SVG 生成与编辑，保留“live text、源文件保留、QA 关卡”的思想，不复制其运行时。

### 为什么先写 spec 而不是直接生成图片

科研示意图的主要失败模式是实体/关系/方向错误，不是渲染质量。`spec.json` 把语义决策显式化，使每个实体、关系、数据都能回到证据；渲染器只负责布局、语法和导出，便于复核和重跑。

### 为什么保留 `partial`

材料缺失、文本冲突、图表没有源数据、源文件无法保留时，`partial` 比伪称 `success` 更符合科研记录要求。`result.json` 会列出限制，评审可以据此判断可信范围。

## 输出契约

`result.json` 顶层包含：

- `case_id`、`status`、`task_type`、`mode`；
- `outputs`：SVG/PDF/PNG/evidence/changes/qa/run.log；
- `counts`：实体、关系、数据面板、证据数量；
- `data`：每个数据面板的系列、长度、是否有误差线；
- `checks`：逐项 QA；
- `uncertainties`、`warnings`、`sources`；
- `artifacts`；
- `result`：summary/status/counts/outputs 的嵌套快照；
- `output_contract` 中的字段（若提供）。
