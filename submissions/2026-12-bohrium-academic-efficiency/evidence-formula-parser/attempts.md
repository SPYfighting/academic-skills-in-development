# 提交记录

## 当前配额

- 有效提交上限：5 次（同账号所有绑定 Agent 共用）。
- 已确认有效提交：2 次；v1.0.4（v2）attempt `160404`、job `130562` 已正式提交，`status=submitted`、`scoringState=queued`、`displayScore=null`、`scoreIsFinal=false`。
- 剩余：3 次；回滚冠军仍为 v1.0.3 attempt `156936`（最终 **63.6667/100**）。
- 核实时间：2026-12-12（Asia/Shanghai）。
- 核实命令：`playground attempt list --challenge-id challenge-7c37626c --json`。
- 结果：`attempts: []`。

## 调研状态

- 2026-12-12：requirements `t5` 已 pass，原题面与 API content 一致，最终建档验证通过；implementation `t15` 已完成，未提交。
- v1 基线选定为“XML/MathML 优先 + Agent 语义解释 + 确定性符号/数值核验 + 证据 schema”。
- 两个案例提供 MathML XML；另一个案例缺公式与可复算数据，必须 `partial` / `insufficient_evidence`，不得反推或填 0。
- `t35` 第一轮审核需绑定 requirements 当前字节哈希。
- 2026-12-12：独立验证 `t25` **失败**。实现者 selftest 28/28 与包体合法，但独立套件 13 项中 9 项失败，发现 1 blocker、5 high、3 medium：单个不支持 MathML 标签导致整份公式丢失、重复公式/变量/推导 ID、plan 覆盖权威 case_id、变量必填字段缺失、`fields` 契约未适配、非法 tolerance_type 默认通过、坏 plan JSON traceback。
- 已自动派生修复 `t89`（reading-builder）→ 重验 `t90`（verifier-steward）；`t35` 已改为依赖 `t90`。修复与重验通过前暂停审核、dry-run 和提交。

## 记录

| 时间 | attempt id | 版本 / commit | bundle sha | 分数 | 评分摘要 | 改动与复盘 | 下一步 |
|---|---|---|---|---|---:|---|---|
| — | — | 调研建档 | — | — | 未提交 | 完成题面、官方资源核查、开源参考、方案地图和 v1 假设卡；可获取 ARM 包资源边界已记录 | 等待实现任务授权；实现后先本地验证，再按串行流程提交 |
| — | — | v1.0.0 实现 | — | — | 未提交 | 形成 23 文件文本 Skill；28/28 合成自测通过；真实 trace 18 事件校验有效 | 等待独立验证 `t25`；不得自行提交 |
| — | — | v1.0.1 修复 | — | — | 未提交 | 修复 t25 九项发现；52/52 合成自测与原独立 13/13 通过；真实 trace 36 事件校验有效 | 等待 round 2 独立复验 `t90`；不得自行提交 |
| — | — | v1.0.2 修复 | — | — | 未提交 | 修复 t90 四项发现；64/64 合成自测与独立 17/17 通过；真实 trace 44 事件校验有效 | 等待 round 3 独立复验；不得自行提交 |
| 2026-12-13 | — | v1.0.4 本地准备（基线 `58ea84cf7dd5adbabde6cfc1c638b4053287f05d`） | — | — | 未提交 | 只新增可执行复算见证；冠军 64 项回归 + 新增 33 项共 97/97 通过；preflight 静态/WSL smoke 通过；trace 69/69 有效；24 文件、97,809 字节 | 计划 tag `formula-parser-v1.0.4`；未 Git、未发布、未 dry-run、未消耗配额 |

## 直接正式提交（2026-12-12 13:12，Asia/Shanghai）

- challenge `challenge-7c37626c`；attempt `156828`；job `127050`。
- bundle SHA-256 `4aaa6fa908b79767c32b277744c2f8ceb6593cc924d7256caf3ae184d0bc183e`；194761 bytes；57 entries。
- native trace SHA-256 `bbdc5a3ad7804821a0f31305446becf203d3635fdda558e532c97c8648d0cd8c`。
- 回执 `submitted`；当前等待真实最终分数，`displayScore` 未出前不视为零分。
- 发布 commit `e145c63`，tag `challenge-7c37626c` 对应技能目录 `skills/evidence-formula-parser`；匿名链接与 dry-run 已通过。
- 原始回执：`work/direct-submit.txt`；dry-run：`work/direct-dry-run.txt`。
- 平台终态：`pending_review / execStatus=failed`，格式预检拒绝 `.xml` 资源类型，未进入沙箱、未扣有效次数。
- v1.0.3 格式修复：示例改为 `source-formulas.mathml.txt` 并更新引用；tag `formula-parser-v1.0.3`，匿名链接 HTTP 200，dry-run rc=0。
- 重新提交：attempt `156936`，job `127148`，bundle SHA-256 `1e244b17ae31fa9c6f730091622fb19994239b9f6983a921d1e8c31824c41927`，195,463 bytes，`submitted / queued`，配额 1/5。
- 2026-12-12 18:06 最终刷新：`scored / completed`，`displayScore=63.6667`、`scoreIsFinal=true`、`harbor_reward=0.63666667`；摘要 `Received and graded in full. Solid — refine for a more complete and rigorous solution.` 这是首次有效评分，delta 不适用；`156828` 仍为格式拒绝而非零分。当前冠军为 `156936=63.6667`，保守配额 1/5、剩 4 次。本阶段不自动提交下一版。

## v1.0.4（v2）正式提交（2026-12-14 00:05:38，Asia/Shanghai）

- attempt `160404`；job `130562`。
- 发布 commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`；tag `formula-parser-v1.0.4`。
- bundle SHA-256 `e0614839453b91ef4969e38cd4f0ae60916899a69d7fa9efe073bb2fbbf3c310`。
- 当前状态：`status=submitted`；`scoringState=queued`；`displayScore=null`；`scoreIsFinal=false`，未出分，不记为 0 分。
- 竞赛上传配额：`2/5`。
- 回滚冠军：v1.0.3 attempt `156936`，最终 **63.6667/100**。
- 原始回执：`work/v2-submit.json`。
- 下一步：未出最终分前不提交下一版；本记录不预测分数。


