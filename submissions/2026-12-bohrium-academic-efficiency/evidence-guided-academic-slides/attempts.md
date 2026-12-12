# attempts：学术 PPT 生成与编辑

## 本方状态

- challenge id：`ppt-6ad93034`
- ARMI：`ARMI:2611.000074v3`
- 第一阶段：未参加。
- 2026-12-13 已正式提交 v1：attempt `158519`、job `128696`，配额 **1/5**；当前 `submitted / queued`，`displayScore=null`、`scoreIsFinal=false`，顶层 `score=0` 不是零分。
- 发布 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，tag `evidence-guided-academic-slides-v1.0.0`；trace 260/260 valid，dry-run 通过，匿名链接 HTTP 200。
- bundle SHA-256 `1b3bc8d6b3e5329527b0fc4072593905d038ac402aee27f4c8f49cec505e9607`，已归档；本地真实 4 页 PPTX/PDF/PNG 不是官方三案成绩。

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
| 2026-12-13 01:42 +08 | `158519` / job `128696` | v1.0.0 / `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0` | `1b3bc8d6b3e5329527b0fc4072593905d038ac402aee27f4c8f49cec505e9607` | submitted / queued；未出分 | 页级证据卡＋科研事实主张校验 | 回执 `work/v1-submit.json`；trace 260/260；dry-run 0 | 等待最终分，不提交 v2 |

## 后续每轮必须补充的证据

1. 实际命令、环境、输入版本、模型/运行信息和 native trace 位置。
2. 该轮假设卡链接、唯一变量、回滚基线。
3. 动态 `output_contract` 字段覆盖检查、`case_id`、结果状态及不确定性。
4. 可编辑源文件、真实 PDF/PNG、逐页证据/渲染/修改记录。
5. dry-run 结果、attempt id、bundle 状态和 Harbor 原始摘要。
6. 相对上一有效版本的观察差异及原因分类；无证据时不写因果结论。
7. GitHub 公开链接的未登录访问验证及附加分是否另计的官方确认；不得自行假设已加 5 分。
