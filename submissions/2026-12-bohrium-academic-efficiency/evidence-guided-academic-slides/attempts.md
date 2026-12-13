# attempts：学术 PPT 生成与编辑

## 本方状态

- challenge id：`ppt-6ad93034`
- ARMI：`ARMI:2611.000074v3`
- 第一阶段：未参加。
- 当前提交：v4 attempt `160407`、job `130564` 已正式提交；`status=submitted`、`scoringState=queued`、`displayScore=null`、`scoreIsFinal=false`，配额 **4/5**。回滚冠军仍为 v1 attempt `158519`（最终 **67.6667/100**）；未出最终分前不提交下一版。
- 发布 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，tag `evidence-guided-academic-slides-v1.0.0`；trace 260/260 valid，dry-run 通过，匿名链接 HTTP 200。
- bundle SHA-256 `1b3bc8d6b3e5329527b0fc4072593905d038ac402aee27f4c8f49cec505e9607`，已归档；本地真实 4 页 PPTX/PDF/PNG 不是官方三案成绩。
- v4 已从 v1 冠军本地重新分支，计划 tag `evidence-guided-academic-slides-v1.3.0`；唯一变量为证据密度感知页面视觉组织。本地 **6/6** 聚焦测试通过、trace **82/82 valid**、preflight **0 error**；未 Git、未提交、无 attempt id，配额仍 **3/5**。

## 串行预算

| 阶段 | 计划 | 进入条件 |
|---|---|---|
| 第 1 次 | 最小“页级主张—证据绑定”基线 | 正式实现后完成真实输入自检、动态契约检查、真实渲染、trace validate 和 dry-run |
| 第 2–3 次 | 每轮只探索一个变量 | 已读取上一轮结果并复盘；从有效冠军分支 |
| 第 4 次 | 针对最大已证实缺口修正 | 有可检验假设，不用堆功能掩盖回退 |
| 第 5 次 | 稳定性、导出、文档和公开链接收尾 | 不新增功能，保留最终修正机会 |

上传失败只能在同一 attempt 上按 CLI 能力重传，不新建提交；任何平台接收、排队、评分中或 0 分都按已消耗处理。

## 提交记录

| 时间 | attempt id | 版本 / commit | bundle SHA | 状态 / 分数 | 本轮唯一变量 | 证据与问题 | 下一步 |
|---|---|---|---|---|---|---|---|
| 2026-12-13 01:42 +08 | `158519` / job `128696` | v1.0.0 / `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0` | `1b3bc8d6b3e5329527b0fc4072593905d038ac402aee27f4c8f49cec505e9607` | **67.6667，final** | 页级证据卡＋科研事实主张校验 | 回执 `work/v1-submit.json`；无分项摘要 | 作为 v2 回滚基线 |
| 2026-12-13 14:55 +08 | `159330` / job `129502` | v1.1.0 / `63337de2ce2452c374f43e68d104814ccaa6d0f1` | `9849c997d02cae872f7e3763a7a64ebf25c2d0e739e333bb766bcb05457668aa` | **65.6667，final**；较 v1 −2 | 论文实际提供部分的完整证据覆盖 | 回执 `work/v2-submit.json`；无分项摘要 | 已回退；v3 从 v1 分支 |
| 2026-12-13 18:01 +08 | `159608` / job `129769` | v1.2.0 / `2a2f8d37980b5945747908a687bd48762d1ad464` | `ee907aac8218f3299495554c7c45f2800df12624b9f4fb6c1898e4b130d1741d` | **62，final**；较 v1 −5.6667 | 非阻断论文部分覆盖清单 | 回执 `work/v3-submit.json`；trace 98/98；dry-run 0；无分项摘要 | 已回退；v4 从 v1 冠军重新分支，不继承 v2 硬门或 v3 覆盖清单 |

## 后续每轮必须补充的证据

1. 实际命令、环境、输入版本、模型/运行信息和 native trace 位置。
2. 该轮假设卡链接、唯一变量、回滚基线。
3. 动态 `output_contract` 字段覆盖检查、`case_id`、结果状态及不确定性。
4. 可编辑源文件、真实 PDF/PNG、逐页证据/渲染/修改记录。
5. dry-run 结果、attempt id、bundle 状态和 Harbor 原始摘要。
6. 相对上一有效版本的观察差异及原因分类；无证据时不写因果结论。
7. GitHub 公开链接的未登录访问验证及附加分是否另计的官方确认；不得自行假设已加 5 分。

## v1.3.0（v4）正式提交（2026-12-14 00:06:24，Asia/Shanghai）

- attempt `160407`；job `130564`。
- 发布 commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`；tag `evidence-guided-academic-slides-v1.3.0`。
- bundle SHA-256 `0d62f5b78dee06158b7388a814cbf54938dfe0a58c3e8fb24cb3a28c2ad00d7d`。
- 当前状态：`status=submitted`；`scoringState=queued`；`displayScore=null`；`scoreIsFinal=false`，未出分，不记为 0 分。
- 竞赛上传配额：`4/5`。
- 回滚冠军：v1 attempt `158519`，最终 **67.6667/100**。
- 原始回执：`work/v4-submit.json`。
- 下一步：未出最终分前不提交下一版；本记录不预测分数。

