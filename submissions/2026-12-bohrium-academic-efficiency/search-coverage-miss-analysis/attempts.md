# 提交记录

当前状态：v1 attempt `156826` 于 2026-12-12 确认为 `evaluation_error / JudgeUnavailable`，未出最终分、未计有效评分；冻结重交。以下保留提交前历史记录。

## 调研状态

- 2026-12-12：requirements `t3` 已 pass，23/23 调研检查通过；本账号仍为 0/5。
- v1 基线为“冻结参考集 + 分层命中判定 + 证据约束漏检分类 + 快照内定向补检与边际增益评估”。
- 独立 v1 假设卡已建立；`t33` 第一轮审核需绑定 requirements 当前字节哈希。

## v1 实现状态

- 2026-12-12：implementation `t13` 已完成，未提交。
- 提交包草案：`outputs/v1/submission`，10 个 UTF-8 文本文件、57,693 bytes、最大单文件 26,945 bytes；无 AppleDouble、Python 缓存、二进制、凭证或个人路径。
- 本地 selftest：18/18 通过；语法错误与 fuzzy fixture 问题已修复并留痕。
- 本轮真实 trace：`work/traces/v1.jsonl`，7/7 events 有效。
- 验证记录：`work/v1-验证记录.md`。
- `GITHUB_URL.txt` 使用计划 tag `search-coverage-miss-analysis-v1.0.0`，等待 release-steward 推送后匿名核验。
- 下一门禁：独立验证 `t23` → 第一轮审核 `t33` → 第二轮审核 `t43` → release-steward `t53`。未 dry-run、未正式提交。
- 2026-12-12：独立验证 `t23` **失败**。实现者 selftest 18/18 与包体合法，但独立套件 11 项中 9 项失败，发现 1 blocker、5 high、3 medium：重复参考 id 键碰撞、参考标识冲突静默合并、同 DOI 元数据冲突仍命中、缺年份误命中、图循环/截断未报告、坏配置 traceback、动态契约与空集状态问题。
- 已自动派生修复 `t81`（search-builder）→ 重验 `t82`（verifier-steward）；`t33` 已改为依赖 `t82`。修复与重验通过前暂停审核、dry-run 和提交。
- 2026-12-12：修复 `t81` 已完成，九项 findings 全部实现，仅修改 `coverage.py`；既有 selftest 18/18、额外十项修复行为断言通过。当前包体 10 文件、63,620 bytes、最大 32,872、AppleDouble 0，无 Python 缓存。
- 重验 `t82` **仍失败（10/15）**：第一轮九项中八项已修复，剩余 F10 high `required_result_fields` 未适配、F11 high 不同 DOI 仍按标题作者年份命中、F12 high 重复候选 id 阻止第二条命中、F13/F14 medium 非 dict incremental event 与畸形 graph edge 静默跳过。
- 已自动派生第三轮修复 `t101` → 重验 `t102`，`t33` 已改为依赖 `t102`。`t101` 因模型 429 RATE_LIMIT 中断，尚未执行修复，待冷却后重派。

## 配额快照

- 查询时间：2026-12-12（Asia/Shanghai）
- 命令：`playground attempt list --challenge-id challenge-0467f5db --json`
- 结果：`attempts: []`、`next_cursor: null`
- 原始输出：[work/own-attempts.json](work/own-attempts.json)
- 解释：本账号当前 0/5；12 月赛保守上限为 5 次。平台题目 JSON 的 `attempts: 238` 是全站快照，不是本账号已用次数。

## 后续记录格式

每次提交后记录：时间、attempt id、版本/commit、bundle SHA-256、真实 `displayScore`/最终状态、评分摘要、单一变量、delta、失败或提升原因、下一步。`pending`、`evaluating` 或顶层 `score=0` 不写成零分。

## 直接正式提交（2026-12-12 13:12，Asia/Shanghai）

- challenge `challenge-0467f5db`；attempt `156826`；job `127048`。
- bundle SHA-256 `7c71cfd5a5f31af02de94d9c6cb460d1ff135596a41647dd085c83a8205ced49`；154331 bytes；33 entries。
- native trace SHA-256 `d27714c9fbfffa3766c92e5ab48cd05356d839825d67e5c40b0cfc5a616e269a`。
- 回执 `submitted`；当前等待真实最终分数，`displayScore` 未出前不视为零分。
- 发布 commit `e145c63`，tag `challenge-0467f5db` 对应技能目录 `skills/search-coverage-miss-analysis`；匿名链接与 dry-run 已通过。
- 原始回执：`work/direct-submit.txt`；dry-run：`work/direct-dry-run.txt`。
- 2026-12-12 15:05 故障刷新：`pending_review / failed`，`harbor_status=evaluation_error`，`displayScore=null`、`scoreIsFinal=false`；`execLog=Standalone evaluation failed: JudgeUnavailable`，`timed_out=False`。未形成有效分，不重交；故障单 `bohrium/search-coverage-scoring-incident.md`。

