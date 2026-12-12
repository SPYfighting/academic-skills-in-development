# SUBMISSION

## 好任务

本 Skill 面向“论文转学术 PPT”：输入为实际论文/科研材料、受众/时长/页数约束、模板或起始 deck；输出为可编辑演示、页级证据映射、讲稿备注、真实渲染预览与 `result.json`。它解决段落顺序贴页、主线丢失、图表引用错位、数字单位改写、模板被覆盖、备注缺失和导出崩版等问题。 Skill 不生成新科研结论，不负责绘图美化或写作润色。

## 好作品

`scripts/discover_case.py` 从实际 PDF 建立页级证据索引；Agent 按 `templates/deck_plan.template.json` 写页级契约；`scripts/deck_plan.py` 校验引用原文、页码、数字、备注与页数；`scripts/build_deck.py` 用 python-pptx 编辑模板/起始 deck 并生成证据表与变更记录；`scripts/render_deck.py` 通过 LibreOffice 生成 PDF、PyMuPDF 生成 PNG；`scripts/build_result.py` 合并动态输出契约。`references/workflow-rules.md` 明确证据、模板、备注与 QA 规则；`examples/` 仅含合成生成器与示例计划。

## 好效果

本轮执行 `work/run_selftest.py`，9 项本地合成测试全部通过：完整论文→证据索引→页契约→模板 PPTX→LibreOffice PDF→PNG→result 正向流程，以及引用原文不匹配、数字无证据、页数超限、备注重复、缺图、动态必填字段、包审计与二进制拒收。正向样例生成 4 页可编辑 PPTX、4 页 PDF、4 张非空 PNG、页级证据映射、变更记录与 `result.json`；真实渲染器为 LibreOffice 24.2.7.2。trace 94 个事件均可用并通过 `playground trace validate`；提交包审计为 21 个 UTF-8 文本文件、大小低于 2 MB、0 错误。

上述结果只证明本地实现行为，不是官方固定案例、基础 Agent 对照增益或平台分数。复杂模板、扫描/加密 PDF、字体缺失与真实隐藏案例仍需平台运行验证。
