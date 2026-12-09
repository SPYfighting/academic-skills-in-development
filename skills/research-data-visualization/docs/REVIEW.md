# 评审说明：科研数据可视化 v5

## 版本定位

v5 是本题第五次、最后一次收尾版本。冠军基线为 v3（attempt `151084`，71.0/100）；v4（attempt `151815`，67.6667/100）的显式计数选型改动已排除。本版本只补齐单图 rendered visual-QA 导出链，不增加图型、统计、清洗或规划功能。

## 可复核改动

- 单图最终 PDF 优先通过 `pdftoppm` 生成 `visual_qa/page-1.png`；工具缺失时复制最终 300 dpi PNG，并在 JSON 的 `method` 中明确记录降级。
- 单图 `result.outputs`、artifacts 与 required QA 包含 visual-QA JSON/page。
- 多面板沿用 v3 路径；无数据仍诚实输出 partial，不生成空图。

## 验证与证据

主流程复跑 13/13 隔离案例符合预期，覆盖中文长表、UCI Iris、UCI Wine SQLite、宽表时间序列、Excel/JSON、契约语义、双面板、显著性、损坏 plan、无数据与两个随包示例。单图正常渲染和无 `pdftoppm` 降级均通过 25/25 QA。v3/v5 单图 plan、绘图数据、SVG 与 PNG 分别一致；仅新增视觉检查交付。

本目录 `docs/example.svg` 是随包合成契约案例的真实输出，供查看图形结构；运行产物、PNG/PDF 和缓存不进入文本提交包。本地测试不等于隐藏案例得分，GitHub 附加分是否计入由主办方决定。
