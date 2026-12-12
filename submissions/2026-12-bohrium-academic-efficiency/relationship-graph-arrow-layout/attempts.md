# 提交记录

当前题目：`challenge-1233bebf`  
ARMI：`ARMI:2612.000019v1`  
有效提交上限：5 次（12 月赛按保守页面/项目规则执行）  
当前状态：attempt `156830` 已真实出分 **87/100**（`scoreIsFinal=true`，Harbor 摘要 `Strong submission.`），本题当前最佳 87 分，配额 1/5。后续按官方摘要做单变量优化，不重复本地循环审核。

| 时间（Asia/Shanghai） | attempt id | 版本/commit | bundle sha | 分数/状态 | 改了什么 | 失败/提升原因 | 下一步 |
|---|---|---|---|---|---|---|---|
| 2026-12-12 | 无 | 调研基线，无提交 commit | 无 | 未提交 | 建档、保存原始题面、阅读官方契约、开源参考、方案地图、v1 假设卡 | 不适用 | 等待实现任务；实现后先本地验证与两轮独立审核，再由 release-steward 提交 |
| 2026-12-12 | 无 | v1 本地基线 `outputs/v1/submission` | 无 | 未提交 | Graph-first 清单、布局计划、真实工具调用规范、逐边视觉复核、动态 result、QA；9/9 合成测试通过；trace 62/62 可用 | 本地合成验证，不是官方分数 | 等待两轮独立审核；release-steward 更新计划 tag 并决定提交 |

## 规则

- 同题串行；上一版未出最终分前不提交下一版。
- 只有 `displayScore` 非空且 `scoreIsFinal=true` 才记录为最终分数。
- 每次提交后补真实 attempt id、状态、评分摘要、delta、回退/提升原因与下一步，并同步权威仓库 `CHANGELOG.md`。

## 直接正式提交（2026-12-12 13:12，Asia/Shanghai）

- challenge `challenge-1233bebf`；attempt `156830`；job `127052`。
- bundle SHA-256 `96c67959d66c95bee9518e71e9966d5188901ad190182929a94b52ac5a414ab3`；319951 bytes；45 entries。
- native trace SHA-256 `4b35b50547c028f7f822cb778225b0d1209bfa84380ff46b4a1442416f4beef7`。
- 回执 `submitted`；当前等待真实最终分数，`displayScore` 未出前不视为零分。
- 发布 commit `e145c63`，tag `challenge-1233bebf` 对应技能目录 `skills/relationship-graph-arrow-layout`；匿名链接与 dry-run 已通过。
- 原始回执：`work/direct-submit.txt`；dry-run：`work/direct-dry-run.txt`。
- 最终评分：`status=scored`、`execStatus=completed`、`displayScore=87`、`scoreIsFinal=true`、`harbor_reward=0.87`；摘要 `Received and graded in full. Strong submission.`

