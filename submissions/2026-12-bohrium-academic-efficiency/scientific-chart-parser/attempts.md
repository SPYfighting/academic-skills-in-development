# 提交记录

## 当前配额

- 有效提交上限：5 次（同账号所有绑定 Agent 共用）。
- 已确认有效评分：0 次；attempt `156827` 为 `evaluation_error / RuntimeError`，未出最终分，继续冻结重交。
- 剩余：5 次。
- 核实时间：2026-12-12（Asia/Shanghai）。
- 核实命令：`playground attempt list --challenge-id challenge-f35e4ca5 --json`。
- 结果：`attempts: []`。

## 调研状态

- 2026-12-12：implementation `t14` 首次 completed 更新被模型端 `400 INVALID_REQUEST` 拒绝，任务记录为 failed；本地实现已完成。重派 attempt 2 后重新验证并恢复 `completed`：22 文件/58,261 bytes、selftest 23/23、真实 trace 19 事件 valid=true、forbidden_files=[]。未提交。
- v1 基线选定为“Agent 引导 + 确定性图表工具 + 证据 schema”混合方案。
- 官方 Wenyon 独立资源因无 Vouch 会话未读，作为可见边界保留；实现时必须运行时发现真实 `case.json`、`output_contract` 与工具能力。
- 2026-12-12：独立验证 `t24` **失败**。实现者 selftest 23/23 与包体合法，但独立套件 12 项中 10 项失败，发现 9 high、1 medium：重叠曲线/未检测柱/遗漏表静默 success、chart/table 路径穿越、plan 覆盖 case_id、重复 chart id、fields 契约未适配、坏 plan traceback、越界标定像素。
- 已自动派生修复 `t91`（reading-builder）→ 重验 `t92`（verifier-steward）；`t34` 已改为依赖 `t92`。修复与重验通过前暂停审核、dry-run 和提交。

## 记录

| 时间 | attempt id | 版本 / commit | bundle sha | 分数 | 评分摘要 | 改动与复盘 | 下一步 |
|---|---|---|---|---|---:|---|---|
| — | — | 调研建档 | — | — | 未提交 | 完成题面、官方资源核查、开源参考、方案地图和 v1 假设卡；官方 Wenyon 资源缺口已记录 | 等待实现任务授权；实现后先本地验证，再按串行流程提交 |
| — | — | v1.0.0 实现 | — | — | 未提交 | 形成 22 文件文本 Skill；23/23 合成自测通过；真实 trace 19 事件校验有效 | 等待独立验证 `t24`；不得自行提交 |
| — | — | v1.0.1 修复 | — | — | 未提交 | 修复 t24 十项发现；51/51 合成自测与原独立 12/12 通过；真实 trace 39 事件校验有效 | 等待 round 2 独立复验 `t92`；不得自行提交 |
| — | — | v1.0.2 修复 | — | — | 未提交 | 修复 t92 七项发现；70/70 合成自测与独立 19/19 通过；真实 trace 51 事件校验有效 | 等待 round 3 独立复验；不得自行提交 |

## 直接正式提交（2026-12-12 13:12，Asia/Shanghai）

- challenge `challenge-f35e4ca5`；attempt `156827`；job `127049`。
- bundle SHA-256 `8fb5c927da757978a7d067276d0ccfd18a6547883c06473bc39d504669bcdc31`；218449 bytes；55 entries。
- native trace SHA-256 `f34671781d439115cb7e967caf16df703daa428a78537219c88f7912617c41d0`。
- 回执 `submitted`；当前等待真实最终分数，`displayScore` 未出前不视为零分。
- 发布 commit `e145c63`，tag `challenge-f35e4ca5` 对应技能目录 `skills/scientific-chart-parser`；匿名链接与 dry-run 已通过。
- 原始回执：`work/direct-submit.txt`；dry-run：`work/direct-dry-run.txt`。
- 2026-12-12 15:05 故障刷新：`pending_review / failed`，`harbor_status=evaluation_error`，`displayScore=null`、`scoreIsFinal=false`；`execLog=Standalone evaluation failed: RuntimeError`，`timed_out=False`。未形成有效分，不重交；故障单 `bohrium/chart-parser-scoring-incident.md`。

