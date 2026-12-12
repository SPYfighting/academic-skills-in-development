# SUBMISSION

## 好任务

本 Skill 面向“已有关系图的箭头校正与版面重排”：输入为原图、正确节点/关系清单、箭头方向与含义、目标版面和允许修改范围；输出为实际修改图、修改说明、视觉复核、QA 与满足案例契约的 `result.json`。它解决的是改图时箭头连错/反向、横竖版转换后节点与文字遮挡、以及科学关系在重排中丢失的问题。 Skill 不发现新机制，也不通过删除节点、标签或关系来腾出空间。

## 好作品

入口 `SKILL.md` 规定真实运行流程；`scripts/graph_skill.py` 负责案例发现、规范节点—边清单、真实工具调用请求、输出校验和动态结果契约；`scripts/graph_geometry.py` 负责画布内节点避障路由、双向起点反向 marker、标签坐标/包围盒与非阻断重叠警告；`scripts/contract.py` 处理 `case_id`、产物路径与必填字段；`scripts/package_qa.py` 检查文本包。`references/` 说明真实图像工具调用与逐边 QA；`schemas/` 定义规范清单；`examples/` 仅含合成输入示例。运行时脚本只依赖 Python 标准库，不假设 Mermaid/Dagre/Graphviz 已安装。

## 好效果

v1 的 9 项合成回归在 v2 中保留；`work/run_selftest_v2.py` 新增 LR/RL/TB/BT 的自环、跨层、反向、平行与双向关系、四方向四平行边回退唯一性、固定画布、malformed bbox、陈旧成功状态、dotted/冲突/权威字段覆盖、非阻断标签重叠和双安装路径完整 mock 流程后，**16/16** 通过。所有几何 case 的相邻线段非零、路线和标签在画布内、线段不进入节点内部，平行路线唯一，QA `layout_geometry=true`；标签重叠仅进入 warnings，不令 QA 失败。TB 合成 PNG 已实际查看，自环和通道可见、标签无重叠。动态未知字段显式写 null 并标 partial，提供 dotted 字段后写入嵌套结构，权威字段不可覆盖，权威必填子字段冲突明确 failed。统一 preflight 检查 17 个 UTF-8 文本文件（99,994 bytes），并运行空目录只读 Skill 的标准库 mock smoke。最终独立复核 blocker/high/medium 均为 0。

上述结果只证明本地实现行为，不是官方隐藏案例、真实生图模型效果或平台分数。真实图像工具 schema、长标签/密集关系/复杂反馈的模型稳定性，以及官方动态契约仍需在平台运行时验证。
