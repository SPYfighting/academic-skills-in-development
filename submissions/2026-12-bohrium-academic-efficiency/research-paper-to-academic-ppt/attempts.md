# 提交记录

当前题目：`ppt-c7b80f0d`  
ARMI：`ARMI:2611.000071v2`  
有效提交上限：5 次（12 月赛按保守页面/项目规则执行）  
当前状态：requirements `t10` 已 pass；v1 本地基线已实现，`t20` 已完成；selftest 9/9、trace 94/94 且 valid=true、package_qa 21 文件/48,855 bytes/0 errors。独立验证 `t30` 失败，已派生修复 `t97` → 重验 `t98`，`t40` 等待 `t98`；尚未提交。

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

