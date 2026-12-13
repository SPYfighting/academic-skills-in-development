# G04 尝试与提交预算

## 当前事实

- challenge：`challenge-f2630d48`；ARMI：`ARMI:2612.000023v1`。
- 第一阶段未参加。
- 当前提交：v3 attempt `160419`、job `130574` 已正式提交；`status=submitted`、`scoringState=queued`、`displayScore=null`、`scoreIsFinal=false`，配额 **3/5**。回滚冠军仍为 v2 attempt `159322`（最终 **97/100**）；未出最终分前不提交下一版。
- 发布 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，tag `scientific-figure-label-layout-v1.0.0`；22/22 合成回归，trace 199/199 valid，dry-run 通过，匿名链接 HTTP 200。
- bundle SHA-256 `524437b038de24cc0ec2f128f262d35caeb0500916f374db530cea3a15753365`，已归档；真实 Harness 样例的非目标保护失败仅作风险证据，不是平台成绩。

## 事件记录

| 日期 | 类型 | 版本 / attempt | 状态与证据 | 下一步 |
|---|---|---|---|---|
| 2026-12-13 | Harbor v1 | `158510` / job `128687` | 最终 **96/100**，`scoreIsFinal=true`，无分项摘要；bundle `524437b0…3365` | 保留为最佳基线；不归因扣分项 |
| 2026-12-13 | Harbor v2 | `159322` / job `129494` | 最终 **97/100**，`scoreIsFinal=true`；release `63337de2…d0f1`；bundle `aa8c86f8…37bb`；回执 `work/v2-submit.json` | 设为 97 分冠军基线；v3 只改栅格确定性局部绘制 |
| 2026-12-13 | 本地实现 v3 | 无 attempt；计划 `scientific-figure-label-layout-v1.2.0` | 13/13 聚焦测试；RGB/RGBA 正例目标外 0 变化；JPEG 明确拒绝；不 Git、不提交 | 保留 v2=97 冠军；无 v3 官方成绩 |
| 2026-12-12 | requirements | `requirements-v1` | 已读三份原始资源并建立方案、参考和假设卡；无平台提交 | 检查文档完整性；实现前解决或显式管理资源缺口 |
| 2026-12-12 | 数据获取 | 无 attempt | task download 已保存 challenge/config/task；Wenyon 数据集因无 Vouch session 失败 | 不重试认证；将案例契约、字体和实际环境标为未知 |
| 2026-12-12 | 本地实现 v1 | `scientific-figure-label-layout-v1.0.0`；无 attempt | 15/15 合成测试通过；共享 smoke 0 错误；trace 131 事件 valid；真实工具标签核对通过但非目标保护失败 | 不提交、不执行 Git；保留证据与风险，等待后续授权流程 |

## 五次预算的保守分配

| 阶段 | 计划次数 | 目的 | 进入条件 |
|---|---:|---|---|
| 调研后基线 | 第 1 次 | 单一推荐基线，带完整提交契约、trace 和 GitHub 材料 | 本地代表性样例、输出检查与 dry-run 均完成 |
| 探索 | 第 2–3 次 | 根据前次反馈，每次只检验一个可归因变量 | 已看到上一版结果并完成复盘 |
| 定向优化 | 第 4 次 | 从当前最佳版本修复最大缺口 | 有反馈支持的可检验假设 |
| 收尾 | 第 5 次 | 稳定性、契约、文档与公开链接核验，不堆新功能 | 前次反馈明确；保留最后修正机会 |

执行规则：串行提交；平台接收即按一次机会处理；上传失败只按原 attempt 重传，不新建；若实际页面规则更严格则按更严格规则。连续两次无提升且没有新假设时停止探索。v2 未出最终分前不得提交 v3。

## 后续出分记录模板（v1 已在上方记录）

- 时间 / attempt id / 本地版本：
- bundle SHA 与 dry-run 证据：
- Harbor 状态、分数与摘要：
- 相对当前最佳的变化及可能原因（区分事实与推断）：
- 唯一变量、验证结果、回滚或保留决定：
- GitHub 5 分材料的未登录访问检查：

不得用计划分数、模型自评或视觉主观判断冒充平台成绩。

## v1.2.0（v3）正式提交（2026-12-14 00:08:53，Asia/Shanghai）

- attempt `160419`；job `130574`。
- 发布 commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`；tag `scientific-figure-label-layout-v1.2.0`。
- bundle SHA-256 `3555043fcf0f5fc7236552d8a0323d453770b68c929265a77d8099d7b6d5dd81`。
- 当前状态：`status=submitted`；`scoringState=queued`；`displayScore=null`；`scoreIsFinal=false`，未出分，不记为 0 分。
- 竞赛上传配额：`3/5`。
- 回滚冠军：v2 attempt `159322`，最终 **97/100**。
- 原始回执：`work/v3-submit.json`。
- 下一步：未出最终分前不提交下一版；本记录不预测分数。

