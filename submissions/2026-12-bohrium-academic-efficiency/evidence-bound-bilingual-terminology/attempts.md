# 提交与尝试记录

## 当前状态

- 题目：`challenge-4ca18f1d`，`ARMI:2612.000035v8`。
- 当前提交：v4 attempt `160418`、job `130572` 已正式提交；`status=submitted`、`scoringState=queued`、`displayScore=null`、`scoreIsFinal=false`，配额 **4/5**。回滚冠军仍为 v3 attempt `159605`（最终 **84/100**）；未出最终分前不提交下一版。
- v3 发布 commit `2a2f8d37980b5945747908a687bd48762d1ad464`，tag `evidence-bound-bilingual-terminology-v1.2.0`；bundle SHA-256 `af19c6ff0761d001b9887a67abc0310a682e09d746434f0ba04b1b2796c2ce30`，真实 C02 成果为 6 collected、1 pending、9 来源、25 证据。
- v1 发布 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，tag `evidence-bound-bilingual-terminology-v1.0.0`；trace 20/20 valid，dry-run 通过，匿名链接 HTTP 200。

## 实际提交日志

| 序号 | 时间 | attempt id | 版本 / commit | bundle sha | 状态 / 分数 | 评分摘要 | 本轮唯一变量 | 下一步 |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-13 01:41 +08 | `158516` / job `128693` | v1.0.0 / `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0` | `a23cbf1971dcdf065e7fe3ca38f422540a66e2a6aea5f9e5e42a548e9743a313` | **80，final** | 无分项摘要 | 证据优先、稳定 ID 的真实术语建表与维护链 | 作为 v2 回滚基线 |
| 2 | 2026-12-13 14:54 +08 | `159328` / job `129500` | v1.1.0 / `63337de2ce2452c374f43e68d104814ccaa6d0f1` | `1adf450e12f15a49fd59162181ae7d7e568a99033b989a70fafed40b442ad2fb` | **81，final** | 无分项摘要；较 v1 **+1** | Agent 独立维护决策、首次 raw 与 raw 后修订 | 当前冠军，v3 回滚基线 |
| 3 | 2026-12-13 18:00 +08 | `159605` / job `129766` | v1.2.0 / `2a2f8d37980b5945747908a687bd48762d1ad464` | `af19c6ff0761d001b9887a67abc0310a682e09d746434f0ba04b1b2796c2ce30` | **84，final** | 无分项摘要；较 v2 **+3**，当前冠军 | 六个 collected 中文规范名的直接中文文献证据 | 从冠军分支 v4，仅处理 T007 证据缺口；不提交 |

此表只登记真实平台提交；本地样例、参考项目历史结果和预测不得填入。

## 五次保守预算的串行计划

| 阶段 | 计划次数 | 目的 | 进入条件 |
|---|---:|---|---|
| 探索 | 第 1 次 | 提交经公开任务实际运行的证据约束建表基线及真实术语成果 | 正式 Skill、七类产物、公开输入、原始输出、文档、公开链接、trace、dry-run 全部就绪 |
| 探索 | 第 2–3 次 | 每次只验证一个可归因架构变量，如维护校验或可选来源映射 | 已读取上一轮反馈；有真实缺陷证据和新假设 |
| 优化 | 第 4 次 | 从当前最佳版本修最大已证实缺口 | 保留原始表、修改记录和公平比较条件 |
| 收尾 | 第 5 次 | 稳定性、关联完整性、文档和公开材料收尾 | 原则上不新增功能，不临时更换领域或灌入示范表 |

## 每轮纪律

1. 提交前写假设卡：基线、唯一变量、对应评分项、真实验证、风险与回滚；不预测具体分数。
2. 一次只交一个版本，未看到上一轮结果不并行提交。
3. 术语表必须来自本次真实积累/维护过程；不能用主办方模拟旧表或示范输出冒充。
4. 如主张质量或效率增益，A/B 必须同输入、模型、工具和预算，唯一差异为 Skill 及资源；否则只报告实际成果与能力。
5. 先 `trace validate` 和 `--dry-run`，再用 Harbor 对应的 `playground submit`。
6. 出分后先记录原始摘要和差异再改版；回退到最佳完整包，不用堆功能掩盖回退。
7. 连续两次无提升且无新可检验假设时停止探索，保留最佳版本。

## 当前阻塞与边界

- 无 Vouch session，Wenyon 数据未下载且不重试；主办方公开案例/common原始材料未落盘，自建C01/C03不冒充其身份。
- C03是自建软件夹具，预置outcome/merges只证明执行器，不证明独立Agent维护能力。
- 无公平A/B，不作任何质量、效率或稳定性增益主张。
- v3 官方 CLI trace validate、匿名公开 URL 和 dry-run 均已通过；v3=84 已 final，v4 尚未平台提交。
- `SCTI-T007` 在 v3 缺本体定义/映射证据；v4 已以真实中英文来源补齐定义、映射和 `CL:0002063` 实例，根 C02 转为 collected，中文名明确标为工作译名。C01/C03 历史维护决策不变；局部阅读和结构 QA 不等于全文或专家语义核验。

## v1.3.0（v4）正式提交（2026-12-14 00:08:05，Asia/Shanghai）

- attempt `160418`；job `130572`。
- 发布 commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`；tag `evidence-bound-bilingual-terminology-v1.3.0`。
- bundle SHA-256 `d9e663c2aa2be308102ea38ad6fa9429b9d52adbbbf55098835c89a08bbe74be`。
- 当前状态：`status=submitted`；`scoringState=queued`；`displayScore=null`；`scoreIsFinal=false`，未出分，不记为 0 分。
- 竞赛上传配额：`4/5`。
- 回滚冠军：v3 attempt `159605`，最终 **84/100**。
- 原始回执：`work/v4-submit.json`。
- 下一步：未出最终分前不提交下一版；本记录不预测分数。

