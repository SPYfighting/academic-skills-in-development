# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 版本 |
|-|-|-|-|-|
| 2026-12-09T13:24:52Z | 152497 | **71.0** | scored / partial；job 122747；配额 1/5 | v1 / `research-cleaning-v1.0.0` |
| 2026-12-09T15:11:12Z | 152664 | 69.6667 | scored；相对 v1 回退 −1.3333；job 122906；配额 2/5 | v2 / `research-cleaning-v2.0.0` |
| 2026-12-10T02:45:36Z | 153158 | **71.3333** | scored / 当前冠军；较 v1 +0.3333（幅度很小）；job 123401；配额 3/5 | v3 / `research-cleaning-v3.0.0`（回到 v1 基线） |
| 2026-12-10T09:13:15Z | 153814 | 待评分 | submitted / evaluating；job 124054；配额 4/5 | v4 / `research-cleaning-v4.0.0` |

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

## v2 提交复盘（假设不成立，归档）

- 目录：`outputs/v2/submission/`；目标版本 `research-cleaning-v2.0.0`。以下保留从本地候选、发布到正式提交的完整记录。
- 唯一变量：显式 workorder/schema 机械适配与执行前预检；不猜单位/缺失/QC/主键、不填补缺失或无效值，不新增数据格式，不改统计科学规则。
- 本地验证：v1 的 3 项回归与 v2 的 6 项正负测试全部通过；包为 25 个 UTF-8 文本文件、151829 bytes，无符号链接/二进制/凭证命中。
- 发布提交：`5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`；固定 tag 匿名链接验证通过；本轮轨迹 18/18 可用。
- dry-run：通过；bundle SHA-256 `4d795b89e917ddf8f7a0adf57dfa1506af07e5e14debed49f1f8b4ee02c8687f`，349,964 bytes。
- 正式提交：attempt `152664`，job `122906`；bundle `work/playground-arm-v2-formal.zip`，349,964 bytes，63 entries；SHA-256 `bf93ab69ae89211fbf0b18fb7c0bbe443152311df3823647efed5d658b56c213`。
- 结果：69.6667，较 v1 冠军 71.0 回退 **−1.3333**；配额 2/5，剩 3 次。
- 判定：单变量「显式 workorder/schema 机械适配 + fail-closed 执行前预检」未转化为平台增益，按项目规则记为**假设不成立**。可能机制包括真实 Harness 中严格门控阻断、额外适配消耗 900 秒预算、fail-closed 后交付不完整；没有分项/运行日志，均不得当作评分细则或确定原因。
- 处置：`outputs/v2/submission/` 保留为已否定假设归档；v3 必须从 `outputs/submission/` v1 复制，不继承 v2 严格预检默认行为。

## v3 提交复盘（当前冠军）

- 目录：`outputs/v3/submission/`；目标版本 `research-cleaning-v3.0.0`。候选从 v1 复制制备，未继承 v2 严格预检；随后经授权流程发布并正式提交。
- 唯一变量：事后自动写 `delivery_audit.json`，只记录原契约字段解析及核心/引用产物存在性、大小、SHA-256；默认不阻断，不改 `result.json`、QA、科学输出或退出状态。
- 验证：v1 原 3 项回归在 v1/v3 均通过；v3 新增 2 项正负测试通过；同输入下 v1 全部既有产物与 v3 逐文件 SHA-256 一致，v3 仅新增审计文件。详见 `work/v3-验证记录.md`。
- 发布提交：`b7719dffd52a547c599db043f69abea86207659f`；固定 tag 匿名链接验证通过；本轮轨迹 18/18 可用。
- dry-run：通过；bundle SHA-256 `e5e9c2747d9d5da0045d45f2c2e75280c8558ceec423c59082ed4c6386d96979`，286,836 bytes。
- 正式提交：attempt `153158`，job `123401`；bundle `work/playground-arm-v3-formal.zip`，286,836 bytes，63 entries；SHA-256 `945bc096a46ecff6a9219f4717b84fafcf47bb9326bb173003fef726e3d00637`。
- 结果：**71.3333**，较 v1 的 71.0 为 **+0.3333**，较 v2 为 +1.6666；v3 为当前冠军，但相对 v1 幅度很小，不夸大审计收益或因果证据。
- Harbor 摘要无分项，不能把提升归因到具体案例或评分点；v2 严格适配/预检假设仍为否定，不恢复。
- 状态：scored，配额 3/5；第四次只做本地定向候选，保留最后 1 次提交机会。

## v4 / attempt 153814

- 目录：`outputs/v4/submission/`；tag `research-cleaning-v4.0.0`；从 v3 冠军复制。
- 唯一变量：早期异常复用契约感知 `build_result`，保留 `status=error`、`case_id`、原契约结构、错误与不确定性；未知科学值仍为空，进程仍退出 1。保留 v3 非阻断审计，不恢复 v2 严格预检。
- 实测：原 3 项、v3 审计 2 项和 v4 新增 3 项测试通过；合法 v3/v4 的 11 个最终输出及 work 文件逐字节一致；26 文件、130,587 bytes 严格审计通过。
- 发布提交：`c4690278d6e82119b21ceabf984d1c76a5296542`；固定 tag 匿名链接验证通过；本轮轨迹 18/18 可用。
- dry-run：通过；bundle SHA-256 `0d1c2c396d9806e49957d600d112b73a4859bfa1c4db7863c0f6f3dfc85b34d1`，308,149 bytes。
- 正式提交：attempt `153814`，job `124054`；bundle `work/playground-arm-v4-formal.zip`，308,149 bytes，65 entries；SHA-256 `d9f41ed7058df6ca59803eb04ceb0789d77fe848cb9de160bd6aa1965272ba46`。
- 状态：submitted / evaluating，配额 **4/5**，仅剩最后 1 次；出分前不提交第五版。若回退，最终版回到 v3。
