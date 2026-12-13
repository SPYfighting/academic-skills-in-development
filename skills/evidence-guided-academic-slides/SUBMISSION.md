# SUBMISSION

## 好任务

结果页最常见且高风险的错误不是“少一条要点”，而是页面主张脱离原文：数字/单位抄错、图号与素材错配、把相关或观察结果扩大成因果结论；局部改一页后，证据卡仍停在旧版本。本作品聚焦这一单一问题，同时保留可编辑 PPTX、备注、真实预览、动态结果与版本记录等交付骨架。

## 好作品

`discover_case.py` 读取实际 PDF，并在图表 manifest 阶段从真实素材字节记录 `figure_id/path/SHA-256`；Agent 按模板建立页级证据卡；`deck_plan.py` 在建页/编辑前核对原文定位、数字单位、图表编号、因果措辞，强制真实 `figure_manifest.json` 与 `evidence_index.figure_assets` 的 `figure_id/path/sha256` 列表完全一致，并重算每个实际图片 SHA-256；`build_deck.py` 只在上述门禁通过后生成可编辑稿、展开证据卡并复制一致的 manifest；`edit_deck.py` 只允许目标页文本/备注局部编辑，先写候选临时 PPTX，证据与非目标页校验通过后才提升为 `presentation.pptx`，失败清除最终/候选接受版；`render_deck.py` 用 LibreOffice/PyMuPDF 生成真实 PDF/PNG 和像素检查；`build_result.py` 保留原动态 `output_contract`，新增 JSON Schema 嵌套 `properties/required`，区分核心 `failed` 与渲染/模板/必填缺失 `partial`。`preflight.py` 是唯一共享 preflight-smoke/包审计入口。

v1.3.0 直接从 v1 冠军分支，只增加证据密度感知的页面视觉组织：核心结论带、完整关键数值/要点区和真实支持图区等比包含；长文自动选择较小但仍可读的字体与更宽正文区，图多页保留更大的图区。证据卡、数字/图号/因果门控、图片字节绑定、局部编辑非目标页比较及真实渲染骨架保持原语义；局部编辑仅增加目标页可见结论同步。合成论文、模板与编辑示例在 `examples/`，不冒充正式案例。

## 好效果

本地聚焦验证实际运行 **6/6 通过**：完整、文多、图多、局部编辑、v1 负面对照和共享 preflight。完整输入同时用 v1 与 v1.3.0 构建，展开后的逐页证据卡完全相等，只有版本 tag 改变；真实嵌入图片 blob 的 SHA-256 与 manifest 一致。文多页保留全部 claim 与 bullets，正文为 19–20 pt；图多输入的第 2–4 页均使用真实绑定图片，图区占内容宽度 45%，无裁切或图/文重叠。错数字、证据移除和图片字节替换仍被 v1 硬门拒绝。

完整、文多、图多和局部编辑四个交付样例均真实生成 4 页可编辑 PPTX、4 页 PDF、4 张 1440×810 PNG、4 页备注、证据映射和 `success` 动态结果；渲染器为 **LibreOffice 26.2.4.2**，最终 **16 张页面 PNG 全部逐页打开复核**，未见明显文字溢出、图/文重叠、裁切或低对比度。局部编辑仅改变 p3，证据卡保持，`before_non_target_sha256` 与 `after_non_target_sha256` 均为 `24cc9897869cd43aa352dc6eb07e029668fac648dd32e6ea32593ee24ef25065`。共享 preflight/包审计为 **0 error，23 个文本文件**；当前 trace **82/82** 事件可用并通过 Playground CLI 0.1.61 `trace validate`。

这些检查只证明本地合成行为，不是官方固定三案、基础 Agent 对照、使用增益或平台分数；不外推原题成绩或预测本题得分。
