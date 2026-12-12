# 提交记录

当前状态：v1 attempt `156825` 于 2026-12-12 确认为 `evaluation_error / JudgeUnavailable`，未出最终分、未计有效评分；冻结重交。以下保留提交前历史记录。

## 调研状态

- 2026-12-12：requirements `t2` 已 pass，23/23 调研检查通过；本账号仍为 0/5。
- v1 基线为“来源绑定快照重放 + 字段级溯源 + 多层去重/冲突消解 + 覆盖/reference graph/增量状态审计”。
- 独立假设卡已建立：`work/假设卡-v1.md`；reviewer-a 在 `t32` 需绑定 requirements 当前字节哈希。

## v1 实现状态

- 2026-12-12：implementation `t12` 已完成，未提交。
- 提交包草案：`outputs/v1/submission`，10 个 UTF-8 文本文件、78,956 bytes、最大单文件 34,296 bytes；无 AppleDouble、Python 缓存、二进制、凭证或个人路径。
- 本地 selftest：14/14 通过；首轮 5 failures 已修复并留痕。
- 本轮真实 trace：`work/traces/v1.jsonl`，9/9 events 有效。
- 验证记录：`work/v1-验证记录.md`。
- `GITHUB_URL.txt` 使用计划 tag `multi-database-replay-v1.0.0`，等待 release-steward 推送后匿名核验。
- 下一门禁：独立验证 `t22` → 第一轮审核 `t32` → 第二轮审核 `t42` → release-steward `t52`。未 dry-run、未正式提交。
- 2026-12-12：独立验证 `t22` **失败**。实现者 selftest 14/14 与包体合法，但独立套件 13 项中 7 项失败，发现 1 blocker、4 high、2 medium：跨来源同 id 导致 merged_id 冲突、字段回退 provenance 错误、外部响应路径丢失、图循环/截断未报告、非法配置 traceback、空输入隐藏契约缺失。
- 已自动派生修复 `t75`（search-builder）→ 重验 `t76`（verifier-steward）；`t32` 已改为依赖 `t76`。修复与重验通过前暂停审核、dry-run 和提交。
- 2026-12-12：修复 `t75` 已完成，七项 findings 全部实现，仅修改 `replay.py`；既有 selftest 14/14、额外九项修复行为断言通过。当前包体 10 文件、84,926 bytes、最大 37,878、AppleDouble 0，无 Python 缓存。
- 重验 `t76` **仍失败（13/16）**：第一轮七项已修复，剩余 F09 blocker 重复 source id 导致 record_id/merged_id 碰撞、F08 high `required_result_fields` 契约未适配、F10 medium 非 dict source 静默跳过。
- 已自动派生第三轮修复 `t93`（search-builder）→ 重验 `t94`（verifier-steward）；`t32` 已改为依赖 `t94`。修复与重验通过前暂停审核、dry-run 和提交。
- 2026-12-12：修复 `t93` 已完成，仅修改 `replay.py`；契约别名、重复 source id、非 dict source 三项均已实现，既有 selftest 14/14、四项内联验证通过。当前包体 10 文件、86,478 bytes、最大 39,430、AppleDouble 0。

## 配额快照

- 查询时间：2026-12-12（Asia/Shanghai）
- 命令：`playground attempt list --challenge-id challenge-5c918ff0 --json`
- 结果：`attempts: []`、`next_cursor: null`
- 原始输出：[work/own-attempts.json](work/own-attempts.json)
- 解释：本账号当前 0/5；12 月赛保守上限为 5 次。平台题目 JSON 的 `attempts: 244` 是全站快照，不是本账号已用次数。

## 后续记录格式

每次提交后记录：时间、attempt id、版本/commit、bundle SHA-256、真实 `displayScore`/最终状态、评分摘要、单一变量、delta、失败或提升原因、下一步。`pending`、`evaluating` 或顶层 `score=0` 不写成零分。

## 直接正式提交（2026-12-12 13:12，Asia/Shanghai）

- challenge `challenge-5c918ff0`；attempt `156825`；job `127047`。
- bundle SHA-256 `8c7488ec11f06b2b3e786ca56c267a94d6cf1e828ebd5c45c2dc65215a2f5bb6`；197333 bytes；33 entries。
- native trace SHA-256 `7b6a966f7b2d1e886bcacf40396c4ecf4eec565037cb566fc7a7915b9a9713f9`。
- 回执 `submitted`；当前等待真实最终分数，`displayScore` 未出前不视为零分。
- 发布 commit `e145c63`，tag `challenge-5c918ff0` 对应技能目录 `skills/multi-database-replay`；匿名链接与 dry-run 已通过。
- 原始回执：`work/direct-submit.txt`；dry-run：`work/direct-dry-run.txt`。
- 2026-12-12 15:05 故障刷新：`pending_review / failed`，`harbor_status=evaluation_error`，`displayScore=null`、`scoreIsFinal=false`；`execLog=Standalone evaluation failed: JudgeUnavailable`，`timed_out=False`。未形成有效分，不重交；故障单 `bohrium/multi-database-scoring-incident.md`。

