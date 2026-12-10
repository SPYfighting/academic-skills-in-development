# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 版本 |
|-|-|-|-|-|
| 2026-12-09T13:25:27Z | 152499 | **69.3333** | scored / partial；job 122749；配额 1/5 | v1 / `statistical-inference-v1.0.0` |
| 2026-12-09T15:11:21Z | 152665 | **70.0** | scored；job 122907；配额 2/5 | v2 / `statistical-inference-v2.0.0` |
| 2026-12-10T02:45:49Z | 153159 | **69.6667** | scored；job 123402；配额 3/5 | v3 / `statistical-inference-v3.0.0` |
| 2026-12-10T09:13:25Z | 153815 | 待评分 | submitted / queued；job 124055；配额 4/5 | v4 / `statistical-inference-v4.0.0`（回到 v2 基线） |

## attempt 152499

- 路线：`playground submit`，Harbor external verifier；模型/框架自报 `SciMaster`。
- 发布提交：`0879f77b362ee41437740626076ac3015f8f3cb2`。
- dry-run：通过；18/18 轨迹事件可用；dry-run bundle SHA-256 `6d18b10af3a9ae2634cddaf033e740f7acc4c4a591b7eb98ddffc3f4dbc00b44`。
- 正式 bundle：`work/playground-arm-v1-formal.zip`，318,048 bytes，59 entries；SHA-256 `2573c3a0687096db153063bbe2dd728ee07ec3f3124dbd8c36d00f3ebd4a936c`。
- 首次假设：设计感知检验与效应量/区间绑定能覆盖独立、多组、配对、分类与 SQLite 案例，并对小样本和零方差诚实降级。
- 验证边界：公开下载仅含元数据；本地 9 项单测和 7 类场景使用合成数据，未运行正式 Concrete/Iris/Wine 案例。
- 评分：Harbor reward 0.69333333，`trace_factor=1`，`scoreIsFinal=true`；摘要为 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`。
- 复盘：首次基线为 69.3333/100；反馈没有具体统计错误或分项，不能据此认定检验选择、区间或解释哪一项失分。下一版需从真实输出契约与可复算案例形成一个单变量假设。
- 下一步：页面 5 次规则优先于 `countsTowardQuota=false`，保守按已用 1 次处理；保留剩余 4 次。

## v2 本地第二次提交候选（未提交）

- 目录：`outputs/v2/submission/`；指定 tag：`statistical-inference-v2.0.0`。
- 唯一变量：真实任务/契约到分析计划的逐行编译、绑定预检与哈希门控；统计公式、设计/单位/配对判定原则和任务指定方法优先级不变。
- 本地验证：v1 的 9 项单测与 7 类场景通过；新增 5 项预检正负测试通过；真实本机 UCI 非官方验证 36 项独立回算通过；包审计通过。详见 `work/v2-验证记录.md`。
- 发布提交：`5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`；固定 tag 匿名链接验证通过；本轮轨迹 18/18 可用。
- dry-run：通过；bundle SHA-256 `8f21d2b9611503383609e723ecc0edcecf09435d476eafc36c9fd5b596e7c597`，397,388 bytes。
- 正式提交：attempt `152665`，job `122907`；bundle `work/playground-arm-v2-formal.zip`，397,388 bytes，65 entries；SHA-256 `e36591671a115ba881eca5864a003169636f6e76a4547a24f10f72fc4347f452`。
- 状态：**scored，70.0/100**，配额 2/5；相对 v1 **+0.6667**，为当前冠军。该幅度接近评估波动，不能据此声称预检门控已证实有效。
- Harbor 摘要仍为通用文本，无分项；不得据此推断评分细则。保留剩余 3 次，第三版仅先在本地制备候选。

## v3 第三次提交（已归档）

- 目录：`outputs/v3/submission/`；指定 tag：`statistical-inference-v3.0.0`。
- 唯一变量：逐分析、数值绑定的结构化解释卡及 QA；统计公式、检验选择、预检门控、设计/单位/配对判定原则不变。
- 本地验证：v2 的 9 项统计单测、5 项预检测试与 7 类场景通过；新增 7 项解释卡正负测试通过；15 个分析、482 项 v2/v3 精确字段比较 0 失败；本地非官方 UCI 36 项独立回算通过。详见 `work/v3-验证记录.md`。
- 发布提交：`b7719dffd52a547c599db043f69abea86207659f`；固定 tag 匿名链接验证通过；本轮轨迹 18/18 可用。
- dry-run：通过；bundle SHA-256 `54cf7be79bc872830a7e2a12a7fb3023155e4767eb817cd3576a3cfa9b961346`，469,762 bytes。
- 正式提交：attempt `153159`，job `123402`；bundle `work/playground-arm-v3-formal.zip`，469,762 bytes，69 entries；SHA-256 `cb52ec5c47e92492d8fc88a368c0db0d4a3482482d54e3443fe1e03c3572e1c0`。
- 状态：**scored，69.6667/100**，配额 3/5；相对 v2 回退 **−0.3333**。解释卡变量记为未转化增益；Harbor 摘要无分项，不能据此确认是假设错误、实现回归还是评估波动。v3 保留归档，但不作为第四版基线；回到 `statistical-inference-v2.0.0`。

## v4 / attempt 153815

- 目录：`outputs/v4/submission/`；tag `statistical-inference-v4.0.0`。只从 v2 冠军复制，不继承 v3 的 `interpretation.py`/解释卡 QA；v3 原目录和记录保留。
- 唯一变量：completed paired-long paired-t 独立数值复核/QA；不改统计执行结果、统计公式、预检门控、设计/单位/配对原则或解释文本。
- 本地验证：19 项单测和 7 类场景通过；paired-long QA 10→19，篡改 statistic/p/CI/方向均检出；15 个分析、508 项既有字段比较 0 失败；本地非官方 UCI 36 项独立回算通过。
- 包审计：27 文件、188,937 bytes，全 UTF-8 文本，无符号链接/二进制/缓存/凭证/个人路径/正式答案。
- 发布提交：`c4690278d6e82119b21ceabf984d1c76a5296542`；固定 tag 匿名链接验证通过；本轮轨迹 18/18 可用。
- dry-run：通过；bundle SHA-256 `24f7028401fca8ec654c3f904fbccc8ed3338458ec760b6f951a5387af8704e1`，424,823 bytes。
- 正式提交：attempt `153815`，job `124055`；bundle `work/playground-arm-v4-formal.zip`，424,823 bytes，67 entries；SHA-256 `beb64a33a37c55dbc9e7174d6b594c3aac6264045c4e574eaf1b8ade471036b2`。
- 状态：submitted / queued，配额 **4/5**，仅剩最后 1 次；出分前不提交第五版。若回退，最终版回到 v2。
