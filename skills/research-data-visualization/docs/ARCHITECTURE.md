# 架构与运行边界

## 执行链

`discover.py` 发现真实数据、任务和输出契约；`contract.py` 编译显式任务约束；`run.py` 形成并执行计划；`charting.py` 生成可编辑 SVG、PDF 与 300 dpi PNG；`accessibility.py` 检查颜色与灰度可辨识性；`qa.py` 从源数据和导出件复核统计口径、视觉编码、物理尺寸与交付完整性。

v5 的单图分支在最终图稿生成后追加 rendered visual-QA 导出，并把 JSON/page 写入结果清单。该步骤只读取既有最终图稿，不回写计划、数据或图形内容。

## 输入与输出

- 输入：案例 `case.json`、`task.md` 及其声明的数据文件；支持原版本已有的 CSV/TSV/JSON/JSONL/Excel/SQLite。
- 工作区：发现清单、原始快照、已解析计划、绘图数据与中间记录。
- 输出：`result.json`、figure SVG/PDF/PNG、数据与统计记录、QA、复合图或单图 visual-QA 页面。

## 失败处理

无数据、无法估计的统计或契约缺失不被伪报为成功；损坏 plan 保留警告并使用原有降级路径。视觉 QA 的 `rendered_pending_agent_review` 表示渲染页已生成、仍需语义查看，不等同于所有科学或视觉判断自动通过。
