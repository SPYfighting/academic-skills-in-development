# 提交记录

当前状态：v1.2.0（v3）attempt `160376`、job `130533` 已正式提交；`status=submitted`、`scoringState=queued`、`displayScore=null`、`scoreIsFinal=false`，保守配额 **3/5**。回滚冠军仍为 v1 attempt `156824`（最终 **67/100**）；未出最终分前不提交下一版。以下保留历史记录。

## 调研状态

- 2026-12-12：requirements `t1` 已通过（verdict=pass），13/13 调研检查通过；本账号仍为 0/5。
- v1 基线为“证据约束语义判定 + 确定性去重/排序/审计”。
- 独立假设卡已建立：`work/假设卡-v1.md`；reviewer-a 在 `t31` 需绑定 requirements 当前字节哈希。

## v1 实现状态

- 2026-12-12：implementation `t11` 已完成，未提交。
- 提交包草案：`outputs/v1/submission`，11 个 UTF-8 文本文件、50,154 bytes、最大单文件 27,484 bytes；无 AppleDouble、Python 缓存、二进制、凭证或个人路径。
- 本地 selftest：12/12 通过；首轮 3 failures / 1 error 已修复并留痕。
- 本轮真实 trace：`work/traces/v1.jsonl`，9/9 events 通过 `playground trace validate`。
- 验证记录：`work/v1-验证记录.md`。
- `GITHUB_URL.txt` 使用计划 tag `literature-screening-ranking-v1.0.0`，等待 release-steward 推送后匿名核验。
- 下一门禁：独立验证 `t21` → 第一轮审核 `t31` → 第二轮审核 `t41` → release-steward `t51`。未 dry-run、未正式提交。
- 2026-12-12：独立验证 `t21` **失败**。实现者 selftest 12/12 与包体合法，但独立套件 12 项中 6 项失败，发现 2 blocker、2 high、1 medium、1 low：未知证据字段借用摘要、自定义标签绕过硬条件、重复 id、缺失元数据、原字段丢失、负 k。
- 已自动派生修复 `t71`（search-builder）→ 重验 `t72`（verifier-steward）；`t31` 已改为依赖 `t72`。修复与重验通过前暂停审核、dry-run 和提交。
- 2026-12-12：修复 `t71` 已完成，六项 findings 全部实现，既有 selftest 12/12、额外八项修复行为断言通过。自检生成的 `__pycache__` 已由 captain 核验路径后清理；当前包体 11 文件、56,311 bytes、最大 33,641、AppleDouble 0。
- 重验 `t72` **仍失败（11/12）**：五项已修复，剩余 F07 blocker——自定义 `core/drop` 冲突时 `semantic_role=uncertain`、`status=partial`，但 label/tier/score/ranking 仍沿用 core0/drop3。
- 已自动派生第三轮修复 `t83`（search-builder）→ 重验 `t84`（verifier-steward）；`t31` 已改为依赖 `t84`。必须建立 reverse role map 同步降级 label/tier/score/ranking；无 uncertain 角色时明确 unsupported/partial。
- 2026-12-12：修复 `t83` 已完成，仅修改 `screen.py`；reverse role map 已同步 label/tier/score/ranking，无 uncertain 角色时输出 unsupported_uncertain/partial。既有 selftest 12/12、四项内联验证通过。当前包体 11 文件、56,906 bytes、最大 34,236、AppleDouble 0。
- 重验 `t84` **仍失败（13/17）**：自定义标签反向映射已修复；剩余 F08 high `required_result_fields` 未适配、F09 medium 空集掩盖契约缺失、F10 high 重复 criterion id 静默通过、F11 medium 非法 label tier 静默赋值。
- AgentTeams 自动验证循环在第 3 轮达到上限，团队状态升级为 `escalated`，不再自动派生 round 4。当前不建议进入 `t31`；需用户决定是否授权人工继续一轮修复。

## 配额快照

- 查询时间：2026-12-12（Asia/Shanghai）
- 命令：`playground attempt list --challenge-id challenge-2dd1f64c --json`
- 结果：`attempts: []`、`next_cursor: null`
- 原始输出：[work/own-attempts.json](work/own-attempts.json)
- 解释：本账号当前 0/5；12 月赛保守上限为 5 次。平台题目 JSON 的 `attempts: 249` 是全站快照，不是本账号已用次数。

## 后续记录格式

每次提交后记录：时间、attempt id、版本/commit、bundle SHA-256、真实 `displayScore`/最终状态、评分摘要、单一变量、delta、失败或提升原因、下一步。`pending`、`evaluating` 或顶层 `score=0` 不写成零分。

## 直接正式提交（2026-12-12 13:12，Asia/Shanghai）

- challenge `challenge-2dd1f64c`；attempt `156824`；job `127046`。
- bundle SHA-256 `24b522637e1b522c72b0082e108725b1e75ed95dcdb23bfdcaf11fb4ee61e43f`；141882 bytes；35 entries。
- native trace SHA-256 `bf8bb470119c221df0ff737ff5a039a321af2c3830be4b21f90d974c74947779`。
- 回执 `submitted`；当前等待真实最终分数，`displayScore` 未出前不视为零分。
- 发布 commit `e145c63`，tag `challenge-2dd1f64c` 对应技能目录 `skills/literature-screening-ranking`；匿名链接与 dry-run 已通过。
- 原始回执：`work/direct-submit.txt`；dry-run：`work/direct-dry-run.txt`。
- 2026-12-12 15:05 最终刷新：`scored / completed`，`displayScore=67`、`scoreIsFinal=true`、`harbor_reward=0.67`；摘要 `Received and graded in full. Solid — refine for a more complete and rigorous solution.` 当前最佳 67，保守配额 1/5。

## v1.1.0（v2）正式提交（2026-12-12 15:46，Asia/Shanghai）

- 假设卡：`work/假设卡-v2.md`。唯一功能变量为路径锚定后的非阻断 best-available 交付；科学筛选、证据、去重和排序算法不变。
- 验证：两轮独立审核最终 pass；20/20 合成回归；preflight 11 文件/65,638 bytes/0 error；空目录 + 只读 Skill 冒烟通过。
- 发布 commit `504104b7cb0aefa69130a31c665c4487cc03e085`，tag `literature-screening-ranking-v1.1.0`；匿名 tree/raw 链接 HTTP 200。
- 真实 trace `work/traces/v2.jsonl` 9/9 valid；dry-run bundle SHA-256 `f2638088513aaa7455e8a855453cdd2e74611ee903191e242738e1077e88a83f`。
- 正式 attempt `157285`，job `127498`；bundle SHA-256 `b72e87de13d4f197c6b7c4f4991991910f0ab4c7b89a8731e0b12e4dd1317487`，158,558 bytes，35 entries；native trace SHA-256 `41ce14bab54a2fc83fc488f6c3bb90d3650627ec36e667e9495812d1a7ef02ad`。
- 回执 `submitted / queued`，配额 2/5；`displayScore=null`、`scoreIsFinal=false`，不是零分。原始摘要见 `work/v2-submit.json`；等待最终分，不提交 v3。
- 2026-12-12 18:06 最终刷新：`scored / completed`，`displayScore=65.6667`、`scoreIsFinal=true`、`harbor_reward=0.65666667`；摘要 `Received and graded in full. Solid — refine for a more complete and rigorous solution.` 较 v1=67 **−1.3333**，v2 回退，冠军保持 v1。摘要无分项，不能把回退归因于某个具体科学规则；本阶段不继续消耗提交次数。

## v1.2.0（v3）本地准备（2026-12-13，未提交）

- 直接由 v1 冠军包 `outputs/v1/submission`（发布 commit `e145c63`）分支到 `outputs/v3/submission`，不沿用 v2 回退改动；假设卡为 `work/v3-假设卡.md`。
- 唯一功能变量：查询目标驱动的直接证据 locator、决定性证据覆盖与置信度校准排序；保留题录/raw、去重、输出顶层与记录字段、评分公式结构、稳定同分和 v1 CLI 异常语义。
- 聚焦合成自验 **17/17** 通过（0 failures / 0 errors）；共享 preflight --smoke `ok=true`，11 文件 / 73,521 bytes / max 37,435 bytes / 0 errors / 0 warnings；当前 trace `work/traces/v3.jsonl` **9/9 valid**。详见 `work/v3-验证记录.md`、`work/selftest-v3-result.json`、`work/preflight-v3.json`。
- `GITHUB_URL.txt` 计划 tag `literature-screening-ranking-v1.2.0`。按本轮授权未 Git、未发布 tag、未匿名核验新链接、未 dry-run、未平台提交；没有 v3 attempt 或官方分数，保守配额仍 **2/5**，冠军仍为 **v1=67**。

## v1.2.0（v3）正式提交（2026-12-14 00:01:03，Asia/Shanghai）

- attempt `160376`；job `130533`。
- 发布 commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`；tag `literature-screening-ranking-v1.2.0`。
- bundle SHA-256 `e54d9e861728de81f93aaa9a7698d42d8476e7ef9ee8e858e07aa2accfe9da00`。
- 当前状态：`status=submitted`；`scoringState=queued`；`displayScore=null`；`scoreIsFinal=false`，未出分，不记为 0 分。
- 竞赛上传配额：`3/5`。
- 回滚冠军：v1 attempt `156824`，最终 **67/100**。
- 原始回执：`work/v3-submit.json`。
- 下一步：未出最终分前不提交下一版；本记录不预测分数。


