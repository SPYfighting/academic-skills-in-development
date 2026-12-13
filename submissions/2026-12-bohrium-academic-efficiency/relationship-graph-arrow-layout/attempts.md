# 提交记录

当前题目：`challenge-1233bebf`  
ARMI：`ARMI:2612.000019v1`  
有效提交上限：5 次（12 月赛按保守页面/项目规则执行）  
当前状态：v3（v1.2.0）attempt `160398`、job `130556` 已正式提交；`status=submitted`、`scoringState=queued`、`displayScore=null`、`scoreIsFinal=false`，保守配额 **3/5**。回滚冠军仍为 v2 attempt `157566`（最终 **88/100**）；未出最终分前不提交下一版。

| 时间（Asia/Shanghai） | attempt id | 版本/commit | bundle sha | 分数/状态 | 改了什么 | 失败/提升原因 | 下一步 |
|---|---|---|---|---|---|---|---|
| 2026-12-12 | 无 | 调研基线，无提交 commit | 无 | 未提交 | 建档、保存原始题面、阅读官方契约、开源参考、方案地图、v1 假设卡 | 不适用 | 等待实现任务；实现后先本地验证与两轮独立审核，再由 release-steward 提交 |
| 2026-12-12 | 无 | v1 本地基线 `outputs/v1/submission` | 无 | 未提交 | Graph-first 清单、布局计划、真实工具调用规范、逐边视觉复核、动态 result、QA；9/9 合成测试通过；trace 62/62 可用 | 本地合成验证，不是官方分数 | 等待两轮独立审核；release-steward 更新计划 tag 并决定提交 |
| 2026-12-13 | 无 | v3 本地版；基线 commit `6b2d3b56633c001222a151108165765e4a73b462`；计划 tag `relationship-graph-arrow-layout-v1.2.0` | 无 | 未提交；配额仍 2/5 | 从 v2 冠军包复制；仅增加边端点端口绑定/同步和拓扑 QA；20/20 合成测试、8 个负例、真实 SVG/PNG 检查通过 | 本地验证，不是 v3 官方分数 | 不 Git、不提交；保留给后续发布决策 |

## 规则

- 同题串行；上一版未出最终分前不提交下一版。
- 只有 `displayScore` 非空且 `scoreIsFinal=true` 才记录为最终分数。
- 每次提交后补真实 attempt id、状态、评分摘要、delta、回退/提升原因与下一步，并同步权威仓库 `CHANGELOG.md`。

## 直接正式提交（2026-12-12 13:12，Asia/Shanghai）

- challenge `challenge-1233bebf`；attempt `156830`；job `127052`。
- bundle SHA-256 `96c67959d66c95bee9518e71e9966d5188901ad190182929a94b52ac5a414ab3`；319951 bytes；45 entries。
- native trace SHA-256 `4b35b50547c028f7f822cb778225b0d1209bfa84380ff46b4a1442416f4beef7`。
- 历史回执 `submitted`；当时等待评分。最终分见本条末尾，当前不再处于等待状态。
- 发布 commit `e145c63`，tag `challenge-1233bebf` 对应技能目录 `skills/relationship-graph-arrow-layout`；匿名链接与 dry-run 已通过。
- 原始回执：`work/direct-submit.txt`；dry-run：`work/direct-dry-run.txt`。
- 最终评分：`status=scored`、`execStatus=completed`、`displayScore=87`、`scoreIsFinal=true`、`harbor_reward=0.87`；摘要 `Received and graded in full. Strong submission.`

## v1.1.0（v2）正式提交（2026-12-12 18:04，Asia/Shanghai）

- 假设卡 `work/v2-假设卡.md`；唯一变量为复杂连接线的几何保真与相应动态契约，科学关系完全由案例输入决定。
- 16/16 合成回归；最终独立复核 pass（blocker/high/medium=0）；17 文件、99,994 bytes、preflight/原生审计 0 error，空目录只读 Skill mock smoke 通过。TB 合成 PNG 已实际查看。
- 发布 commit `6b2d3b56633c001222a151108165765e4a73b462`，tag `relationship-graph-arrow-layout-v1.1.0`；匿名 tree、`SKILL.md`、`graph_geometry.py` 均 HTTP 200。
- 真实 trace `work/traces/v2-selftest.jsonl` 170/170 valid；`--dry-run --no-auto-skills` 通过。
- attempt `157566`，job `127763`；bundle SHA-256 `06c6577397e38ab7b063bddf02c522941e2604919937bd4f64ed8891d9858f0b`，663,642 bytes，47 entries；native trace SHA-256 `74da078ed2d649835583ba8826b065c0f7468d33f9750a18f777e94f2bf577a6`。
- 回执与 18:06 刷新均为 `submitted / queued`，配额 2/5；bundle 已归档为 `bohrium/migration-quarantine/submission-bundles/playground-arm-157566.zip`。
- 实时最终结果：`displayScore=88`、`scoreIsFinal=true`、`harbor_reward=0.88`；相对 v1 的 87 分 **delta=+1**，v2 设为新冠军。下一版仅从 `outputs/v2/submission` 分支；2026-12-13 的 v3 工作未提交，配额仍为 2/5。

## v1.2.0（v3）正式提交（2026-12-14 00:03:52，Asia/Shanghai）

- attempt `160398`；job `130556`。
- 发布 commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`；tag `relationship-graph-arrow-layout-v1.2.0`。
- bundle SHA-256 `7673d8c39518239a0c49b5786f858c0ea67849c424526139679ca47e0be9c44e`。
- 当前状态：`status=submitted`；`scoringState=queued`；`displayScore=null`；`scoreIsFinal=false`，未出分，不记为 0 分。
- 竞赛上传配额：`3/5`。
- 回滚冠军：v2 attempt `157566`，最终 **88/100**。
- 原始回执：`work/v3-submit.json`。
- 下一步：未出最终分前不提交下一版；本记录不预测分数。


