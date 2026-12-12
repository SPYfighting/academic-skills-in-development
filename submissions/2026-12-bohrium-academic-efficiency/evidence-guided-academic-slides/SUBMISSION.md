# SUBMISSION

## 好任务

结果页最常见且高风险的错误不是“少一条要点”，而是页面主张脱离原文：数字/单位抄错、图号与素材错配、把相关或观察结果扩大成因果结论；局部改一页后，证据卡仍停在旧版本。本作品聚焦这一单一问题，同时保留可编辑 PPTX、备注、真实预览、动态结果与版本记录等交付骨架。

## 好作品

`discover_case.py` 读取实际 PDF，并在图表 manifest 阶段从真实素材字节记录 `figure_id/path/SHA-256`；Agent 按模板建立页级证据卡；`deck_plan.py` 在建页/编辑前核对原文定位、数字单位、图表编号、因果措辞，强制真实 `figure_manifest.json` 与 `evidence_index.figure_assets` 的 `figure_id/path/sha256` 列表完全一致，并重算每个实际图片 SHA-256；`build_deck.py` 只在上述门禁通过后生成可编辑稿、展开证据卡并复制一致的 manifest；`edit_deck.py` 只允许目标页文本/备注局部编辑，先写候选临时 PPTX，证据与非目标页校验通过后才提升为 `presentation.pptx`，失败清除最终/候选接受版；`render_deck.py` 用 LibreOffice/PyMuPDF 生成真实 PDF/PNG 和像素检查；`build_result.py` 保留原动态 `output_contract`，新增 JSON Schema 嵌套 `properties/required`，区分核心 `failed` 与渲染/模板/必填缺失 `partial`。`preflight.py` 是唯一共享 preflight-smoke/包审计入口。

首版相对 v0 只增加“页级证据卡 + 事实主张核对”及其局部编辑一致性约束，不增加模板重建、图表重绘、页序搜索或字体适配变量。合成论文、模板与编辑示例在 `examples/`，不冒充正式案例。

## 好效果

本地对照以同一合成计划和同一构建/渲染骨架比较：v0 只检查来源卡片存在及原文定位，v1 额外执行数字、图号与因果范围硬校验。`work/run_selftest_v1.py` 实际运行 **18/18 通过**：合法页在 v0/v1 均通过；错引原文被两者拒绝；错数字、错图号、因果扩大和缺图均由 v0 放行而 v1 拦截；换不相关图片、替换绑定图片字节、单独篡改 evidence index hash 均被拒绝。新增独立子案只改真正 `figure_manifest.json` 的 path 或 hash，二者均被拒绝，构建失败且没有 PPTX，也不复制不一致 manifest。局部编辑保留 EV3/EV4 原证据卡、非目标页哈希不变并生成 v1→v2 版本；证据移除和候选保存后的非目标页变化均拒绝，失败目录无 `presentation.pptx` 或候选临时稿。完整真实产物 `build_result` 探针覆盖 JSON Schema 嵌套必填缺失 `partial`、填实后 `success`、核心证据缺失 `failed`，原列表式契约正向仍通过。双安装路径、模板占位符降级、渲染失败和三类核心文件缺失均通过检查。

正向样例真实生成 4 页可编辑 PPTX、4 页 PDF、4 张 1440×810 PNG、4 页备注、证据映射和 `success` 动态结果；渲染器为 **LibreOffice 26.2.4.2**，并进行了逐页像素检查与第 1–4 页人工图像复核，另打开局部编辑后第 3 页。最终正向页和局部编辑页未见图/文重叠或裁切。无占位符模板和渲染器缺失保留可编辑核心并标 `partial`，核心文件缺失标 `failed`。共享 preflight/包审计为 **0 error，23 个文本文件，117983 bytes**；真实 trace **260/260** 事件可用（user 1 / assistant 148 / tool 111，全部 `reused:false`）并通过 `playground trace validate`。图表 hash 绑定证明提取/manifest 时的来源字节身份，不声称通用视觉语义识别。

这些检查只证明本地合成行为，不是官方固定三案、基础 Agent 对照、使用增益或平台分数；不外推原题成绩或预测本题得分。
