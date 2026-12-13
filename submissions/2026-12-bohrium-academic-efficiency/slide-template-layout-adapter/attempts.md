# attempts：学术 PPT 模板与格式适配

## 本方状态

- challenge id：`ppt-710fbc72`
- ARMI：`ARMI:2611.000103v2`
- 第一阶段：未参加。
- v3 attempt `159609`、job `129770` 已于 2026-12-13 正式提交，配额 **3/5**，当前 `submitted / queued`、`scoreIsFinal=false`；回滚冠军为 v1=71.6667。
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
| 2026-12-13 18:02 +08 | `159609` / job `129770` | v1.2.0 / `2a2f8d37980b5945747908a687bd48762d1ad464` | `239441c30ea7f1afd469b2587e8265104099434e067fa1859db6fd685d63b368` | submitted / queued；未出分 | 目标主题驱动的整册字体/颜色规范化 | 回执 `work/v3-submit.json`；trace 52/52；dry-run 0 | 等待最终分，不提交 v4 |

## v3 实现证据

- 日期：2026-12-13；目录 `outputs/v3/submission`；计划 tag `slide-template-layout-adapter-v1.2.0`。
- 从 v1 完整复制，唯一变量为目标主题驱动的安全文本字体/颜色/字号规范化与局部语义保留；假设卡 `work/v3-假设卡.md`。
- 聚焦自验 `work/v3-selftest-result.json`：6/6；真实 6 页渲染与逐页看图完成；trace `work/traces/v3.jsonl` 52/52 valid；preflight 0 错误。
- 无 attempt id、bundle、dry-run、官方分数或 Git 操作；不根据本地结果预测平台提升。

## 后续每轮必须补充的证据

1. 实际命令、环境、输入版本、模型/运行信息和 native trace 位置。
2. 该轮假设卡链接、唯一变量、回滚基线。
3. 每页 slide→layout→master 关系、placeholder 类型/`idx`、主题/字体继承及本地例外清单。
4. 整册逐页渲染、偏差记录、内容/图号/来源保持检查及最后有效版本位置。
5. 动态 `output_contract` 字段覆盖检查、`case_id`、结果状态及不确定性。
6. dry-run 结果、attempt id、bundle 状态和 Harbor 原始摘要。
7. 相对上一有效版本的观察差异及原因分类；无证据时不写因果结论。
8. GitHub 公开链接的未登录访问验证及附加分是否另计的官方确认；不得自行假设已加 5 分。
