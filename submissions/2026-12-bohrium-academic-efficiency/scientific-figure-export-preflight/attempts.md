# 提交记录

当前题目：`challenge-aa714625`  
ARMI：`ARMI:2612.000029v1`  
有效提交上限：5 次（12 月赛按保守页面/项目规则执行）  
当前状态：requirements `t9` 已 pass；v1 本地基线已实现，`t19` 已完成；selftest 10/10、trace 52/52 且 valid=true、package_qa 16 文件/49,859 bytes/0 errors。独立验证 `t29` 失败，已派生修复 `t87` → 重验 `t88`，`t39` 等待 `t88`；`t87` 因 429 RATE_LIMIT 中断，待串行重派；尚未提交。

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

