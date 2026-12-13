# attempts：学术 PPT 模板与格式适配

## 本方状态

- challenge id：`ppt-710fbc72`
- ARMI：`ARMI:2611.000103v2`
- 第一阶段：未参加。
- 当前提交：v4 attempt `160410`、job `130568` 已正式提交；`status=submitted`、`scoringState=queued`、`displayScore=null`、`scoreIsFinal=false`，配额 **4/5**。回滚冠军仍为 v1 attempt `158524`（最终 **71.6667/100**）；未出最终分前不提交下一版。
- 发布 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，tag `slide-template-layout-adapter-v1.0.0`；trace 138/138 valid，dry-run 通过，匿名链接 HTTP 200。
- bundle SHA-256 `5e5665610415274acaedea2f425e80fe93422b5202195df91775662d0887d28a`，已归档；本地真实 6 页 PPTX/PDF/PNG 不是官方三案成绩。

## 串行预算

| 阶段 | 计划 | 进入条件 |
|---|---|---|
| 第 1 次 | 最小“真实母版/版式/占位符继承 + 整册一致性”基线 | 正式实现后完成真实输入自检、动态契约检查、真实渲染、trace validate 和 dry-run |
| 第 2–3 次 | 每轮只探索一个变量 | 已读取上一轮结果并复盘；从有效冠军分支 |
| 第 4 次 | 针对最大已证实缺口修正 | 有可检验假设，不用堆功能掩盖回退 |
| 第 5 次 | 稳定性、导出、文档和公开链接收尾 | 不新增功能，保留最终修正机会 |

上传失败只能在同一 attempt 上按 CLI 能力重传，不新建提交；任何平台接收、排队、评分中或 0 分都按已消耗处理。

## 提交记录

| 时间 | attempt id | 版本 / commit | bundle SHA | 状态 / 分数 | 本轮唯一变量 | 证据与问题 | 下一步 |
|---|---|---|---|---|---|---|---|
| 2026-12-13 01:43 +08 | `158524` / job `128701` | v1.0.0 / `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0` | `5e5665610415274acaedea2f425e80fe93422b5202195df91775662d0887d28a` | **71.6667，final** | 真实 layout/master/placeholder 映射驱动整册适配 | 回执 `work/v1-submit.json`；无分项摘要 | 作为 v2 回滚基线 |
| 2026-12-13 14:56 +08 | `159332` / job `129504` | v1.1.0 / `63337de2ce2452c374f43e68d104814ccaa6d0f1` | `233162d4948ecdfd41e5e2e985ae278113568039542e6da7dc67e46eaa256d56` | **63.3333，final**；较 v1 −8.3334 | 复杂对象 XML 与 OPC 关系保留 | 回执 `work/v2-submit.json`；trace 52/52；无分项摘要 | 回滚 v1；v3 仅做主题字体/颜色规范化，不沿用复杂对象改动 |
| 2026-12-13 18:02 +08 | `159609` / job `129770` | v1.2.0 / `2a2f8d37980b5945747908a687bd48762d1ad464` | `239441c30ea7f1afd469b2587e8265104099434e067fa1859db6fd685d63b368` | **66，final**；较 v1 −5.6667 | 目标主题驱动的整册字体/颜色规范化 | 回执 `work/v3-submit.json`；trace 52/52；dry-run 0；无官方分项摘要 | 回滚 v1；v4 仅做源几何优先的最小目标主题适配，不继承 v3 字体颜色清除 |

## v3 实现证据与 v4 分支

- 日期：2026-12-13；v3 目录 `outputs/v3/submission`；tag `slide-template-layout-adapter-v1.2.0`；attempt `159609` 最终 **66**，已回退。
- v3 从 v1 完整复制，唯一变量为目标主题驱动的安全文本字体/颜色/字号规范化与局部语义保留；假设卡 `work/v3-假设卡.md`。
- v3 聚焦自验 `work/v3-selftest-result.json`：6/6；真实 6 页渲染与逐页看图完成；trace `work/traces/v3.jsonl` 52/52 valid；preflight 0 错误。
- v4 目录 `outputs/v4/submission`；从冠军 v1 完整复制，复制时 **18/18** 文件 SHA-256 一致；tag `slide-template-layout-adapter-v1.3.0`。不继承 v2 复杂对象改动或 v3 字体颜色清除；本轮不 Git、不平台提交。
- v4 聚焦自验 `work/v4-selftest-result.json`：**6/6**；6 页 15 对象 0 EMU 几何一致、6/6 z-order/主题链/内容/备注/图片哈希通过；真实 6 页 PDF/PNG 并逐页看图，源第 3 页标题溢出原样保留并有源渲染对照。
- v4 trace `work/traces/v4.jsonl`：**50/50** CLI valid；`work/preflight-v4.json`：**0 error / 0 warning，19 files，131085 bytes**。无新 attempt、bundle、dry-run 或官方分数。

## 后续每轮必须补充的证据

1. 实际命令、环境、输入版本、模型/运行信息和 native trace 位置。
2. 该轮假设卡链接、唯一变量、回滚基线。
3. 每页 slide→layout→master 关系、placeholder 类型/`idx`、主题/字体继承及本地例外清单。
4. 整册逐页渲染、偏差记录、内容/图号/来源保持检查及最后有效版本位置。
5. 动态 `output_contract` 字段覆盖检查、`case_id`、结果状态及不确定性。
6. dry-run 结果、attempt id、bundle 状态和 Harbor 原始摘要。
7. 相对上一有效版本的观察差异及原因分类；无证据时不写因果结论。
8. GitHub 公开链接的未登录访问验证及附加分是否另计的官方确认；不得自行假设已加 5 分。

## v1.3.0（v4）正式提交（2026-12-14 00:07:13，Asia/Shanghai）

- attempt `160410`；job `130568`。
- 发布 commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`；tag `slide-template-layout-adapter-v1.3.0`。
- bundle SHA-256 `2add6750418268bc7c44812bfb2f3c85d4bdb6da0f9457df14f93773051622db`。
- 当前状态：`status=submitted`；`scoringState=queued`；`displayScore=null`；`scoreIsFinal=false`，未出分，不记为 0 分。
- 竞赛上传配额：`4/5`。
- 回滚冠军：v1 attempt `158524`，最终 **71.6667/100**。
- 原始回执：`work/v4-submit.json`。
- 下一步：未出最终分前不提交下一版；本记录不预测分数。

