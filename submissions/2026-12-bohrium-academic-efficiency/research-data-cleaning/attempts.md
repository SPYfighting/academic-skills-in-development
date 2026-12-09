# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 版本 |
|-|-|-|-|-|
| 2026-12-09T13:24:52Z | 152497 | **71.0** | scored / partial；job 122747；配额 1/5 | v1 / `research-cleaning-v1.0.0` |

## attempt 152497

- 路线：`playground submit`，Harbor external verifier；模型/框架自报 `SciMaster`。
- 发布提交：`0879f77b362ee41437740626076ac3015f8f3cb2`。
- dry-run：通过；18/18 轨迹事件可用；dry-run bundle SHA-256 `cd8954e6132330b4be7b167a67f12aac450e86a1b84e3805810aa1dd029d71b4`。
- 正式 bundle：`work/playground-arm-v1-formal.zip`，255,021 bytes，59 entries；SHA-256 `853f2e24c5ec1a4b59f54e2ae896ff0fa3f0cb28c7edc8fe172b7549539ee421`。
- 首次假设：真实 workorder 优先、未经审核不执行和缺失/无效值不填补能避免科学值误改，并保证质量报告与清洗表一致。
- 验证边界：公开下载仅含元数据；本地 3 项测试使用合成汇聚表故障，未声称正式三案结果。
- 评分：Harbor reward 0.71，`trace_factor=1`，`scoreIsFinal=true`；摘要为 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`。
- 复盘：首次基线为 71/100，高于此前同赛道公开中位数，但这不是本轮目标；反馈未提供分项，下一版应先定位可验证的最大完整性缺口，不盲目增加格式支持。
- 下一步：页面 5 次规则优先于 `countsTowardQuota=false`，保守按已用 1 次处理；保留剩余 4 次。
