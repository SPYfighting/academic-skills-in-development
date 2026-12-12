# SUBMISSION

## 好任务

本 Skill 面向“论文转学术 PPT”：输入为实际论文/科研材料、受众/时长/页数约束、模板或起始 deck；输出为可编辑演示、页级证据映射、讲稿备注、真实渲染预览与 `result.json`。它解决段落顺序贴页、主线丢失、图表引用错位、数字单位改写、模板被覆盖、备注缺失和导出崩版等问题。 Skill 不生成新科研结论，不负责绘图美化或写作润色。

## 好作品

`scripts/discover_case.py` 从实际 PDF 建立页级证据索引；Agent 按 `templates/deck_plan.template.json` 写页级契约；`scripts/deck_plan.py` 校验引用原文、页码、数字、备注与页数；`scripts/build_deck.py` 用 python-pptx 编辑模板/起始 deck 并生成证据表与变更记录；`scripts/render_deck.py` 尝试通过 LibreOffice/PyMuPDF 生成 PDF/PNG，失败时保留真实报告和可编辑 PPTX；`scripts/build_result.py` 合并动态输出契约并区分核心 failed 与渲染/模板 partial。`references/workflow-rules.md` 明确证据、模板、备注与 QA 规则；`examples/` 仅含合成生成器与示例计划。

## 好效果

v1 的 9 项合成回归在 v2 中保留；`work/run_selftest_v2.py` 新增缺渲染器、转换失败、无占位符模板、三类核心文件缺失、双安装路径与渲染超时测试后，**15/15** 通过。正向样例仍生成 4 页可编辑 PPTX、4 页 PDF、4 张非空 PNG、证据映射、变更记录与 success 结果；缺渲染器/转换失败保留 PPTX 并标 partial，核心文件缺失标 failed。无占位符模板已真实渲染并抽查版面。统一 preflight 对 21 个 UTF-8 文本文件给出 0 error，空目录只读 Skill 的结果组装 smoke 通过；该 smoke 不冒充完整 PPT 构建。

上述结果只证明本地实现行为，不是官方固定案例、基础 Agent 对照增益或平台分数。复杂模板、扫描/加密 PDF、字体缺失与真实隐藏案例仍需平台运行验证。
