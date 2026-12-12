# 提交记录

当前题目：`ppt-c7b80f0d`  
ARMI：`ARMI:2611.000071v2`  
有效提交上限：5 次（12 月赛按保守页面/项目规则执行）  
当前状态：v1 attempt `156833` 最终 **69/100**，仍是冠军；v1.1.0（v2）attempt `157401`（job `127608`）于 18:43 刷新为 `pending_review / evaluation_error`，Harbor 125 / sandbox `ConnectRefused`，`displayScore=null`、`scoreIsFinal=false`。这是平台执行故障，不是零分；冻结重交，不提交 v3。以下保留历史记录。

| 时间（Asia/Shanghai） | attempt id | 版本/commit | bundle sha | 分数/状态 | 改了什么 | 失败/提升原因 | 下一步 |
|---|---|---|---|---|---|---|---|
| 2026-12-12 | 无 | 调研基线，无提交 commit | 无 | 未提交 | 建档、保存原始题面、阅读官方契约、开源参考、方案地图、v1 假设卡 | 不适用 | 等待实现任务；实现后先本地验证与两轮独立审核，再由 release-steward 提交 |
| 2026-12-12 | 无 | v1 本地基线 `outputs/v1/submission` | 无 | 未提交 | Evidence-first 页契约、模板 PPTX、证据映射、备注、LibreOffice 渲染、动态 result；9/9 合成测试通过；trace 94/94 可用 | 本地合成验证，不是官方分数 | 等待两轮独立审核；release-steward 更新计划 tag 并决定提交 |

## 规则

- 同题串行；上一版未出最终分前不提交下一版。
- 只有 `displayScore` 非空且 `scoreIsFinal=true` 才记录为最终分数。
- 每次提交后补真实 attempt id、状态、评分摘要、delta、回退/提升原因与下一步，并同步权威仓库 `CHANGELOG.md`。

## 直接正式提交（2026-12-12 13:12，Asia/Shanghai）

- challenge `ppt-c7b80f0d`；attempt `156833`；job `127054`。
- bundle SHA-256 `cee1ea9d092851288c91cd848db9a6aaec7c552acdbae960a6ca24b2147dd7d2`；370269 bytes；55 entries。
- native trace SHA-256 `eeb6105884ee94e1b0db9e4abe7532088e9853872cd113456898eb5c0b09f8b6`。
- 回执 `submitted`；当前等待真实最终分数，`displayScore` 未出前不视为零分。
- 发布 commit `e145c63`，tag `ppt-c7b80f0d` 对应技能目录 `skills/research-paper-to-academic-ppt`；匿名链接与 dry-run 已通过。
- 原始回执：`work/direct-submit.txt`；dry-run：`work/direct-dry-run.txt`。
- 2026-12-12 15:05 最终刷新：`scored / completed`，`displayScore=69`、`scoreIsFinal=true`、`harbor_reward=0.69`；摘要 `Received and graded in full. Solid — refine for a more complete and rigorous solution.` 当前最佳 69，保守配额 1/5。

## v1.1.0（v2）正式提交（2026-12-12 16:55，Asia/Shanghai）

- 假设卡 `work/v2-假设卡.md`；唯一变量为路径锚定与核心/渲染分层交付，科学页契约不变。
- 两轮独立审核最终 pass；15/15 合成回归；正向与无占位符模板真实渲染；preflight/原生审计 21 文件/78,045 bytes/0 error，空目录只读 Skill 结果 smoke 通过。
- 发布 commit `a20056444cba5363f574bd3cc9f4a841b31cee93`，tag `research-paper-to-academic-ppt-v1.1.0`；匿名 tree/raw 可读。
- trace 7/7 valid；dry-run SHA-256 `b2244bf6b84c17ed6220ea1f4bdc257d8d670c58cd16f41e41b66f181f6b6263`。
- attempt `157401`，job `127608`；bundle SHA-256 `15b42a4bdb5871e7a0433b87f5902dd55385353b6a77e62edff79f4d7d51e7d5`，190,013 bytes，55 entries；native trace SHA-256 `c4d9661999001b45616cd7d2c1028471f211862d266479acfdaedf055418a096`。
- 回执 `submitted / queued`，配额 2/5；2026-12-12 18:06 曾为 `submitted / evaluating`。18:43 最终刷新转为 `pending_review / execStatus=failed / evaluation_error`：verifier return code 125，sandbox `ConnectRefused`，`displayScore=null`、`scoreIsFinal=false`。顶层 `score=0` 不是零分；冠军保持 v1=69，冻结重交。故障摘要 `work/attempt-157401-evaluation-error.json`，项目记录 `bohrium/ppt-v2-scoring-incident.md`。

