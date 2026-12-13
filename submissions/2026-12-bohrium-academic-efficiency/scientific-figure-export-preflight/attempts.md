# 提交记录

当前题目：`challenge-aa714625`  
ARMI：`ARMI:2612.000029v1`  
有效提交上限：5 次（12 月赛按保守页面/项目规则执行）  
当前状态：v2（v1.1.0）attempt `160422`、job `130578` 已正式提交；`status=submitted`、`scoringState=queued`、`displayScore=null`、`scoreIsFinal=false`，配额 **2/5**。回滚冠军（当前最佳）仍为 v1 attempt `156831`（最终 **0/100**）；未出最终分前不提交下一版。

| 时间（Asia/Shanghai） | attempt id | 版本/commit | bundle sha | 分数/状态 | 改了什么 | 失败/提升原因 | 下一步 |
|---|---|---|---|---|---|---|---|
| 2026-12-12 | 无 | 调研基线，无提交 commit | 无 | 未提交 | 建档、保存原始题面、阅读官方契约、开源参考、方案地图、v1 假设卡 | 不适用 | 等待实现任务；实现后先本地验证与两轮独立审核，再由 release-steward 提交 |
| 2026-12-12 | 无 | v1 本地基线 `outputs/v1/submission` | 无 | 未提交 | Matplotlib 原生导出、TIFF/PDF/EPS 独立预检、动态 result、QA；10/10 合成测试通过；trace 52/52 可用 | 本地合成验证，不是官方分数 | 等待两轮独立审核；release-steward 更新计划 tag 并决定提交 |

## 规则

- 同题串行；上一版未出最终分前不提交下一版。
- 只有 `displayScore` 非空且 `scoreIsFinal=true` 才记录为最终分数。
- 每次提交后补真实 attempt id、状态、评分摘要、delta、回退/提升原因与下一步，并同步权威仓库 `CHANGELOG.md`。

## 直接正式提交（2026-12-12 13:12，Asia/Shanghai）

- challenge `challenge-aa714625`；attempt `156831`；job `127053`。
- bundle SHA-256 `87b5e9e687f529ee64ac425f85dac707ab832bebec11eeef4c8864ae95b2bdd3`；219457 bytes；45 entries。
- native trace SHA-256 `9327a2884b5cda6c71fc0a8b020790dd900f8b37de5b036cec0e2195d60cc5fe`。
- 回执 `submitted`；当前等待真实最终分数，`displayScore` 未出前不视为零分。
- 发布 commit `e145c63`，tag `challenge-aa714625` 对应技能目录 `skills/scientific-figure-export-preflight`；匿名链接与 dry-run 已通过。
- 原始回执：`work/direct-submit.txt`；dry-run：`work/direct-dry-run.txt`。
- 最终评分：`status=scored`、`execStatus=completed`、`displayScore=0`、`scoreIsFinal=true`、`harbor_reward=0`；摘要 `The grader did not find a complete, genuinely-derived solution`。

## v2 本地分支（2026-12-13，未提交）

- 基线：attempt `156831` 的 v1；目录 `outputs/v2/submission`；计划 tag `scientific-figure-export-preflight-v1.1.0`。
- 唯一变量：补齐原始 CSV → 统计/Figure → 可编辑 SVG → TIFF/PDF/EPS → 带 SHA-256 的 result 链；保留 v1 格式探针与 QA。
- 实际验证：自验 12/12；独立复算 25/25；trace 62/62 usable，CLI 0.1.61 `valid=true`；共享 preflight 5/5、0 error。真实产物在 `outputs/v2/validation/`。
- 本轮不 Git、不 dry-run、不提交、不增加配额；没有新官方分数，不能把本地通过写成官方提升。

## v1.1.0（v2）正式提交（2026-12-14 00:09:40，Asia/Shanghai）

- attempt `160422`；job `130578`。
- 发布 commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`；tag `scientific-figure-export-preflight-v1.1.0`。
- bundle SHA-256 `e387d1229755106386cf9fc374b17f0f4953d94a50d4ff69cc10014a892554e9`。
- 当前状态：`status=submitted`；`scoringState=queued`；`displayScore=null`；`scoreIsFinal=false`，未出分，不记为 0 分。
- 竞赛上传配额：`2/5`。
- 回滚冠军（当前最佳）：v1 attempt `156831`，最终 **0/100**。
- 原始回执：`work/v2-submit.json`。
- 下一步：未出最终分前不提交下一版；本记录不预测分数。


