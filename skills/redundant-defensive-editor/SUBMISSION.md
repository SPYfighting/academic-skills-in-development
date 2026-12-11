# 好任务

本 Skill 面向“完整科学讨论稿中的冗余防御性表达清理”：输入为研究记录、完整原稿和编辑要求，输出为完整修订稿、主要改动及材料依据。它处理无据疑虑、先设立再否认的强主张和反复削弱发现的空泛退让，同时保护非随机设计、阴性结果、真实限制、作者建议、锁定文本和授权范围。它不判断作者身份，不做全文自由改写，也不把删除量当作质量目标。

# 好作品

入口 `SKILL.md` 规定证据绑定的最小编辑流程；`references/editing-workflow.md` 定义候选判定与 edit-plan schema；`scripts/editor_tool.py` 只做输入发现、DOCX/文本抽取、改动一致性、保护项、证据来源、结果 JSON 与导出校验；`scripts/audit_package.py` 检查纯文本包限制。模型负责科学语义判断，脚本不调用网络、不自动改写正文、不因可恢复警告阻断完整交付。规范化保留比较符方向、正负号、单位词头、±、%、°、×、除号及全角变体；新增或改变的数值、单位和比较符必须在所引来源范围内可定位。保护项仅大小写/标点差异时导出完整稿并标 `partial`，真实删除仍硬失败。

# 好效果

本地使用明确标注的自备中英文合成案例验证，不代表官方固定案例或评分。2026-12-12 的 `work/run_selftest.py` 实跑为 23/23 通过，覆盖三类冗余清理、必要限定/阴性结果/真实限制/作者建议/锁定文本保护、零修改、部分结果、坏 JSON、缺失材料、空原稿、缺字段、未知证据源、保护项缺失、未登记差异、超长输入、DOCX 抽取、确定性导出和提交包审计；新增符号族正反例、数值漂移正反例、QA 空保护、真实正文/文件比较与大小写/标点语义等价反例。当前包体审计为 9 个 UTF-8 文本文件、52,520 bytes、0 error；唯一 warning 是计划 tag 待 release-steward 发布后核验。最终命令与结果保存在题目 `work/selftest/results.json`、`work/selftest/package-audit.json`；本地自检日志为 `work/traces/v1.jsonl`，本轮真实 agent trace 为 `work/traces/v1-agent.jsonl`。Trace 状态为 `valid=true`，命令与输出见 `work/traces/v1-agent-validation.json`。固定 C01–C03 未公开获得，本 Skill 不含其预制答案；实际官方表现仍待平台评测。
