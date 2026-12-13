# SUBMISSION

## 好任务

本 Skill 面向科研图稿中“给定正确标签后的精确替换与中英双语排版”：输入原图、标签 ID、给定目标文字/中英对照、语言绑定、目标区域与字体约束，输出实际修改图、逐标签核对、画布/非目标审计和动态 `result.json`。v2 只改变执行策略：由允许生成式整图编辑，改为**原图像素/矢量对象保留的画布锁定局部文字渲染**。它不以排版为由缩略文本，不自行翻译、不删科学限定语、不增加未要求语言。

## 好作品

`SKILL.md` 规定双安装路径、确定性局部渲染、受限局部背景辅助、最终视觉复核和验收。`scripts/label_layout.py` 保留 v1 逐标签 ID／精确目标／语言绑定、文字测量、显式/软换行、渲染后逐字门禁和动态结果；新增 `scripts/canvas_lock.py`，在源 SVG DOM 中仅替换目标文字对象，并独立比较源/最终画布属性及排除目标后的完整非目标 DOM。对于支持的 PNG，直接解码源/最终文件并要求目标区域外零像素变化；尺寸变化、非目标路径漂移、整图包装/重绘及最终生成式来源均失败。生成模型只允许辅助无法确定性完成的目标区域局部背景修复，之后必须在原图上确定性装配，不能整图替代。

内置确定性文字渲染为 SVG→SVG；PNG 有像素审计，但实际文字绘制依赖运行环境可用的确定性编辑器，不支持的格式 fail closed。`canvas_audit.json`、`label_audit.json`、`visual_review.json`、`generation_runs.json`、`qa.json` 与 `result.json` 共同约束最终产物；缺图或越界图片路径仍完整落盘失败结果。`scripts/contract.py` 处理动态字段和安全路径，`scripts/package_qa.py` 审计文本包。

## 好效果

`work/run_selftest_v2.py` 的 **15/15** 项聚焦合成测试通过：三个示例的 v1/v2 manifest/layout 完全一致；真实读取源 SVG 的英文正例保持 1000×600 画布且非目标对象哈希一致；双语、科学符号、限定语与显式/软换行不退化；错字、删限定、额外语言、漏标签、非目标文字变化、整图包装、尺寸变化、保护路径漂移及最终生成式来源均被拒绝。实际 PNG 编码/解码测试覆盖目标内修改正例、目标外单像素反例和尺寸反例。缺图/外部 `--image` 的 `result.json`、`qa.json`、标签与画布审计完整且为 failed。

共享 `preflight_pkg --smoke` 为 **0 错误、0 警告、23 个文本文件**，空目录 smoke 的 `canvas_locked=true`、结果 synthetic/partial。当前 `work/traces/v2.jsonl` 为 **157/157 events usable**、CLI `valid=true`，user/assistant/tool 均为当前运行事件且全部 `reused:false`。详细证据见 `work/v2-验证记录.md`、`work/preflight-v2.json`、`work/trace-v2-validation.json`。

v1 attempt `158510` 的官方最终成绩为 **96/100**，`scoreIsFinal=true`，无分项摘要；v1 commit 为 `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`。v1 真实 `generate_image` 自制样例曾观察到画布尺寸变化、曲线/标记漂移和重复水印，但这些观察**不是官方 96 分的已知扣分原因**。上述 15 项测试、smoke 和 trace 只证明本地实现行为，不声称 v2 官方成绩、隐藏案例效果或相对 96 分的提升。本轮未执行 Git、平台提交或独立多轮审核。
