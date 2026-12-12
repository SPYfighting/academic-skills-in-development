# G03 尝试与提交预算

## 当前事实

- challenge：`challenge-0000dcf9`；ARMI：`ARMI:2612.000022v2`。
- 第一阶段未参加。
- 2026-12-13 已正式提交 v1：attempt `158504`、job `128681`，配额 **1/5**。
- 当前 `submitted / queued`，`displayScore=null`、`scoreIsFinal=false`；顶层 `score=0` 不是零分。
- 发布 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，tag `localized-image-version-editor-v1.0.0`；trace 174/174 valid，dry-run 通过，匿名链接 HTTP 200。
- bundle SHA-256 `5824cd3fe91957bfda36be90894fe43ae9f679cccaf805be94590bfef34aa1a8`，已归档；出最终分前不得提交下一版。

## 事件记录

| 日期 | 类型 | 版本 / attempt | 状态与证据 | 下一步 |
|---|---|---|---|---|
| 2026-12-13 | Harbor v1 | `158504` / job `128681` | submitted / queued；bundle `5824cd3f…a1a8`；回执 `work/v1-submit.json` | 等待最终分，不提交 v2 |
| 2026-12-12 | requirements | `requirements-v1` | 已读三份原始资源并建立方案、参考和假设卡；无平台提交 | 检查文档完整性；实现前解决或显式管理资源缺口 |
| 2026-12-12 | 数据获取 | 无 attempt | task download 已保存 challenge/config/task；Wenyon 数据集因无 Vouch session 失败 | 不重试认证；将案例契约和实际环境标为未知 |

## 五次预算的保守分配

| 阶段 | 计划次数 | 目的 | 进入条件 |
|---|---:|---|---|
| 调研后基线 | 第 1 次 | 单一推荐基线，带完整提交契约、trace 和 GitHub 材料 | 本地代表性样例、输出检查与 dry-run 均完成 |
| 探索 | 第 2–3 次 | 根据前次反馈，每次只检验一个可归因变量 | 已看到上一版结果并完成复盘 |
| 定向优化 | 第 4 次 | 从当前最佳版本修复最大缺口 | 有反馈支持的可检验假设 |
| 收尾 | 第 5 次 | 稳定性、契约、文档与公开链接核验，不堆新功能 | 前次反馈明确；保留最后修正机会 |

执行规则：串行提交；平台接收即按一次机会处理；上传失败只按原 attempt 重传，不新建；若实际页面规则更严格则按更严格规则。连续两次无提升且没有新假设时停止探索。当前 v1 未出最终分，不得提交下一版。

## 出分后的记录模板（尚未发生）

- 时间 / attempt id / 本地版本：
- bundle SHA 与 dry-run 证据：
- Harbor 状态、分数与摘要：
- 相对当前最佳的变化及可能原因（区分事实与推断）：
- 唯一变量、验证结果、回滚或保留决定：
- GitHub 5 分材料的未登录访问检查：

不得用计划分数、模型自评或视觉主观判断冒充平台成绩。
