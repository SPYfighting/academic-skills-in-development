# SUBMISSION.md

## 好任务

本 Skill 面向“去除稿件中的冗余防御性表达”：输入完整讨论、研究记录和编辑要求，产出完整修订稿、主要改动说明和材料依据。适用于需要删除无据疑虑、先设立再否认的强主张和反复空泛退让，同时保留必要科学限定、阴性结果、真实限制、作者建议和锁定文本的场景。不处理全文重写、科学结论生成或 AI 检测。

## 好作品

v1.0.2 将 v1 的“复杂 plan 校验脚手架”改为“直接完整编辑 + 轻量 finalize”。Agent 先读全部材料，按语义功能决定 revise/keep/review，再写完整 revised.md 与 changes.md；`scripts/finalize.py` 只负责输入清单、哈希、结果契约和诚实状态，不再要求调用方构造复杂 plan。入口 SKILL.md、references/editing-workflow.md 与脚本分工明确。

## 好效果

官方 v1.0.1 attempt 156177 已真实出分 5/100，摘要为未发现完整、真实推导方案。v1.0.2 的唯一变量是修复这一完整交付缺口。本地合成 smoke test 验证 finalize 能导出完整正文、改动说明、result.json/QA 并保留动态契约字段；本地结果不代表官方分数。P01/固定案例未获得，未伪造。
