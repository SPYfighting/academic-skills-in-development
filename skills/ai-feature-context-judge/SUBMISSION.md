# 好任务

本 Skill 面向“脚本圈出的 AI 式表达是否构成编辑问题”的逐候选复核：输入为完整 Word/文本原稿、候选清单、作者范围、锁定要求、术语与研究设计说明，输出为每个候选的严格二元判断、语境功能、可回查依据与处理方向。它保护定义、方法顺序、条件、否定、证据与结论边界，不判断作者身份、不改写原文、不扩大候选范围。这项工作值得做，因为形式命中本身不能说明表达在当前学术语境中是否有问题。

# 好作品

入口 `SKILL.md` 规定“锚点恢复 → 语境包 → 特征/功能分离 → 严格二元 → 依据与方向 → 契约核对”的流程；`references/judgment-schema.md` 定义候选与判断 schema；`scripts/context_judge.py` 只做 DOCX/文本抽取、候选白名单、锚点匹配、ID 覆盖率、二元值、证据来源、锁定 span、结果 JSON、QA 与导出；`scripts/audit_package.py` 检查纯文本包限制。脚本不调用网络、不自动判定语义、不改写正文、不因可恢复警告阻断完整判断列表。v2 显式锚定安装目录，并在处理失败时保留已有允许字段、输出三件 best-available 产物；不补造 verdict，实际写盘失败仍非零。

# 好效果

本地使用明确标注的合成 Word/文本 smoke test 验证，不是官方 P01/M02，也不代表官方固定案例或评分。v1 的 23/23 行为回归在 v2 中保留；v2 新增失败清单保留、内部异常和写盘失败测试后，`work/run_selftest_v2.py` 实跑 **26/26** 通过。统一 `preflight_pkg.py --smoke` 对 12 个 UTF-8 文本文件、58,669 bytes 给出 0 error，并在空工作目录与只读 Skill 副本中实际生成完整两候选 `result.json`、`judgments.md`、`qa.json`。记录见 `work/selftest-v2/results.json` 与 `work/preflight-v2.json`。P01 因无 Vouch 会话未获得，本 Skill 不含伪造或改名的 P01/M02 记录；该缺口继续保留。
