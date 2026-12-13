# 提交记录

当前状态：v1.2.0（v3）attempt `160390`、job `130547` 已正式提交；`status=submitted`、`scoringState=evaluating`、`displayScore=null`、`scoreIsFinal=false`，保守配额 **3/5**。回滚冠军仍为 v2 attempt `157333`（最终 **67.6667/100**）；未出最终分前不提交下一版。

## 调研状态

- 2026-12-12：requirements `t7` 已 pass，63/63 核验通过；选定“语境绑定的语义判别 + 确定性契约检查”v1 基线，尚未实现、未 dry-run、未提交。
- 固定 Word、公开 P01、共用输出要求与 `resources.yaml` 因无 Vouch 会话未获得。
- **P01 是 M02 必需材料**：合成 smoke test 只能证明实现行为，不得冒充 P01/M02。`t57` 正式提交门禁要求真实 P01/M02，或主办方书面确认可缺交/接受扣分风险。

| 时间（UTC） | attempt id | 分数 | 状态 | 版本 |
|---|---|---:|---|---|
| — | — | — | 无提交 | requirements 调研阶段 |

## v1 本地候选（非 attempt）

- 日期：2026-12-12；目录 `outputs/v1/submission/`，Skill `ai-feature-context-judge` v1.0.0。
- 唯一变量：是否加载 v1 Skill；内部仅实现语境绑定的语义判别与确定性契约检查。
- 本地合成 smoke test 23/23 通过；t95 修复后包体审计 9 个 UTF-8 文本文件、48,844 bytes、0 error。
- 真实本地 trace：`work/traces/v1.jsonl`；未执行平台 dry-run 或正式提交。
- P01/M02 未获得，未伪造或改名；缺口保留到 integration 门禁。
- 详细记录：`work/v1-验证记录.md`。本地结果不代表官方评分或 P01/M02 完成。
- 2026-12-12：implementation `t17` 已完成；独立验证 `t27` **失败**。实现者 selftest 23/23 与包体合法，但独立套件 11 项中 7 项失败，发现 1 blocker、3 high、3 medium：畸形 locked_spans 被忽略、无效证据行、改写别名、output_contract 丢字段、materials 外候选、坏 DOCX/UTF-8 traceback。
- 修复 `t79` 已完成：F01–F07 全部关闭；指定 Verify 23/23、t27 独立套件 11/11、临时验收 11/11，仅修改 `context_judge.py`。
- 重验 `t80` **仍失败（14/15）**：第一轮七项已修复，剩余 F08 blocker——dotted `result.text` 回填时覆盖主 result 列表，4 条候选判断丢失。
- 已自动派生第三轮修复 `t95`（writing-builder）→ 重验 `t96`（verifier-steward）；`t37` 已改为依赖 `t96`。P01/M02 仍缺失，`t57` 提交硬门禁不变；修复与重验通过前暂停审核、dry-run 和提交。
- 2026-12-12：修复 `t95` 已完成，仅修改 `context_judge.py`；dotted 契约不再覆盖主 result，保留列表并 partial/limitations。指定 selftest 23/23、独立套件 15/15、临时冲突验收 6/6；当前包体 9 文件/48,844 bytes/0 error。

## 直接正式提交（2026-12-12 13:12，Asia/Shanghai）

- challenge `ai-53cb5f80`；attempt `156829`；job `127051`。
- bundle SHA-256 `b55caf665848ed93a4f8197e6b718b881f65c7fcf52b9bed8c2029ef4133f5f9`；115681 bytes；31 entries。
- native trace SHA-256 `a33ed6c6fe8b64d548581933b39220ba72cfd55f9f76a36417b5a928d37b786f`。
- 回执 `submitted`；当前等待真实最终分数，`displayScore` 未出前不视为零分。
- 发布 commit `e145c63`，tag `ai-53cb5f80` 对应技能目录 `skills/ai-feature-context-judge`；匿名链接与 dry-run 已通过。
- 原始回执：`work/direct-submit.txt`；dry-run：`work/direct-dry-run.txt`。
- 2026-12-12 15:05 最终刷新：`scored / completed`，`displayScore=65`、`scoreIsFinal=true`、`harbor_reward=0.65`；摘要 `Received and graded in full. Solid — refine for a more complete and rigorous solution.` 当前最佳 65，保守配额 1/5。

## v1.1.0（v2）正式提交（2026-12-12 16:18，Asia/Shanghai）

- 假设卡：`work/v2-假设卡.md`。唯一变量为路径锚定与非阻断 best-available 交付；语义判断规则不变。
- 两轮独立审核无 blocker/high；26/26 合成回归；preflight 与原生审计均 12 文件/58,669 bytes/0 error，空目录只读 Skill 冒烟通过。
- 发布 commit `15d7104d814924c47929e9a7226a45764cb4ecdb`，tag `ai-feature-context-judge-v1.1.0`；匿名 tree/raw 可读。
- trace 7/7 valid；dry-run SHA-256 `24383fe8ed7c76f84af90d80c5f7cc9fece48637a7dbec964c5aaddef6d9dc23`。
- attempt `157333`，job `127541`；bundle SHA-256 `c1cf1088f16a63360998135089fe2c625294835f154425ab731416fa61cc2799`，141,898 bytes，37 entries；native trace SHA-256 `0b3b8d88a11a03b1d9faa7b130ec08a0046b7d3918d5d0f8c5e9af1541dc74d2`。
- 回执 `submitted / queued`，配额 2/5；`displayScore=null`、`scoreIsFinal=false`，不是零分。摘要见 `work/v2-submit.json`；等待最终分，不提交 v3。
- 2026-12-12 18:06 最终刷新：`scored / completed`，`displayScore=67.6667`、`scoreIsFinal=true`、`harbor_reward=0.67666667`；摘要 `Received and graded in full. Solid — refine for a more complete and rigorous solution.` 较 v1=65 **+2.6667**，v2 成为冠军。摘要无分项，不能把提升归因于某个具体语义规则；本阶段不继续消耗提交次数。

## v3 本地候选（2026-12-13，非 attempt）

- 从 `outputs/v2/submission` 复制到 `outputs/v3/submission`，Skill 递增为 v1.2.0；计划 tag `ai-feature-context-judge-v1.2.0`。
- 唯一变量为语境敏感的处理动作校准：在既有 `handling_direction` 内标注 `保留 / 微调 / 重写 / 需证据`，按学术语域、受众、作者意图、局部/全局与保真约束选择最小必要动作；其他规则与输出契约不变。
- 最终合成回归 **28/28**；包体 **13 文件、70,149 bytes、0 error**；共享 preflight smoke 通过；`work/traces/v3.jsonl` CLI **7/7 valid**。详见 `work/v3-假设卡.md` 与 `work/v3-验证记录.md`。
- 按用户要求未执行 Git、未发布 tag、未 dry-run 提交、未正式提交、未进行多轮审核；无新 attempt，保守配额仍为 **2/5**。P01/M02 缺口不变。

## v1.2.0（v3）正式提交（2026-12-14 00:02:43，Asia/Shanghai）

- attempt `160390`；job `130547`。
- 发布 commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`；tag `ai-feature-context-judge-v1.2.0`。
- bundle SHA-256 `55e18dbce7a9a8b7b60fa3391165dd930c938d621a6f66418d53cd0e1b00b7f7`。
- 当前状态：`status=submitted`；`scoringState=evaluating`；`displayScore=null`；`scoreIsFinal=false`，未出分，不记为 0 分。
- 竞赛上传配额：`3/5`。
- 回滚冠军：v2 attempt `157333`，最终 **67.6667/100**。
- 原始回执：`work/v3-submit.json`。
- 下一步：未出最终分前不提交下一版；本记录不预测分数。



