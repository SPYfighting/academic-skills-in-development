# SUBMISSION

## 好任务

本 Skill 面向“已有关系图的箭头校正与版面重排”：输入为原图、正确节点/关系清单、箭头方向与含义、目标版面和允许修改范围；输出为实际修改图、修改说明、视觉复核、QA 与满足案例契约的 `result.json`。它解决的是改图时箭头连错/反向、横竖版转换后节点与文字遮挡、以及科学关系在重排中丢失的问题。 Skill 不发现新机制，也不通过删除节点、标签或关系来腾出空间。

## 好作品

入口 `SKILL.md` 规定真实运行流程；`scripts/graph_skill.py` 负责案例发现、规范节点—边清单、目标方向布局计划、真实工具调用请求、输出校验和动态结果契约；`scripts/contract.py` 处理 `case_id`、产物路径与必填字段；`scripts/package_qa.py` 检查文本包。`references/` 说明真实图像工具调用与逐边 QA；`schemas/` 定义规范清单；`examples/` 仅含合成输入示例。运行时脚本只依赖 Python 标准库，不假设 Mermaid/Dagre/Graphviz 已安装。

## 好效果

本轮执行 `work/run_selftest.py`，9 项本地合成测试全部通过：正向 TB 重排、长标签与双向/抑制箭头边界、未知端点异常、缺少视觉复核异常、缺少契约产物异常、未知必填字段需覆盖、mock 导出确定性、提交包审计、二进制拒收。合成输出包含真实 PNG/SVG、`graph_manifest.json`、`layout_plan.json`、`visual_review.json`、`modification_notes.md`、`qa.json` 与 `result.json`；`qa.ok=true`，合成运行如实标为 `partial` 且 `official_score=false`。提交包审计为 16 个 UTF-8 文本文件、大小低于 2 MB、0 错误。当前 trace 62 个事件均可用并通过 `playground trace validate`。

上述结果只证明本地实现行为，不是官方隐藏案例、真实生图模型效果或平台分数。真实图像工具 schema、长标签/密集关系/复杂反馈的模型稳定性，以及官方动态契约仍需在平台运行时验证。
