# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 说明 |
|-|-|-|-|-|
| 2026-12-08 07:12 | 150516 | 53 | scored / partial | 首次 Harbor 提交；bundle SHA-256 `373adcfaa53bb2cc7a1de047701a4a73c8c40d0f97ccf36e53b89c60776ca38e`；配额 1/5；Skill commit `f42406dba6a424f999b545af545cc046d3649403` |
| 2026-12-08 09:50 | 150662 | 58.33 | scored / partial | 第二版 Harbor 提交；bundle SHA-256 `137dba89c4394019077c76e01d77e53718f0dbf79c2305ddec36e53f8ba086f9`；配额 2/5；Skill commit `97e9cda` |
| 2026-12-08 13:27 | 150916 | 58.33 | scored / partial | 第三版 Harbor 提交；bundle SHA-256 `65f0076c8efdfdffd5081867548112868051ffd2e84296f2958ae1dee5f3758e`；配额 3/5；Skill commit `c38914d`；tag `faithful-rewrite-v1.2.0` |
| 2026-12-08 14:51 | 151064 | — | verifier infrastructure failure | 第四版提交已创建但未评分；2026-12-09 平台错误详情显示 verifier return code 125、sandbox `ConnectRefused`，无 Harbor 分项或作品反馈；平台页面未分配 ARMI 编号；额度页面仍显示已用 4/5；bundle SHA-256 `fb802956d02b9949e388184fd0612fecd1b2de888c926d7ece1ef625c664e132`；Skill commit `8c60103` |
| 2026-12-09 07:14 | 151822 | — | submitted / evaluating | 第五次提交；复用原始 v1.3.0 bundle 与真实轨迹，只检验评测链；job `122073`；最新查询 `received / evaluating`；bundle SHA-256 `fb802956d02b9949e388184fd0612fecd1b2de888c926d7ece1ef625c664e132`；API `countsTowardQuota=false`，按页面口径保守停止后续提交 |

## 第四版改动

- 新增 `references/ai-patterns.md`，覆盖 21 类中英文 AI 表达模式。
- 新增 `pattern_code` 和第二遍 pattern sweep。
- 新增 8 目标 AI-pattern 回归案例，验证虚假对比、收尾、三段式、限定词、权威、防御性免责、必要限制、中文冗余和被动句。
- 更新 NOTICE，记录 humanizer、Humanizer-zh 与 anti-defensive-writing 的概念来源；未复制源码或受许可限制文本。

## 第三版改动

- 读取 `/input/task.md`、共用任务、共用输出要求和 `output_contract`。
- 分离 `review_note`、`review_flag` 与 `pending_review`；已解释差异不再强制 `partial`。
- 保真片段空白归一化匹配；增加高亮/批注回退候选与内容控件标签识别。
- 增加 C01-like、C02-like、C03-like 三个各 8 目标的聚焦回归案例。

## 第二版改动

- 固定 `/skills/weekly-skill` 绝对路径并提供 `/app/submission` 回退。
- 扩展裸编号、中文括号和批注编号识别。
- 增加逐目标保真摘要、`replacements` 别名和作者要求/锁定文本 scope。
- 增加短合成示例与 12–18 次工具调用目标。

## 提交前检查

- `playground trace validate`：通过，503 个 JSONL 事件、223 个可用事件。
- `playground submit --dry-run`：通过，238 个轨迹步骤；关闭自动技能推断，避免夹带无关 Skill。
- 提交包：10 个 UTF-8 文本文件，53,949 bytes；无二进制、无凭证。
- GitHub 公共 API 未登录访问：HTTP 200。
- 本地回归：9 目标合成案例、34 条保真记录、0 自动检查错误；4 类失败路径通过。
- 官方 P01 Word 未包含在公开下载中，已在 `P01_RUN_RECORD.md` 如实记录。

## 结果对比

- 第一次：53.00/100。
- 第二次：58.33/100，提高 5.33 分。
- 两次均为 Harbor 完整评分、0 执行错误、partial；评分日志不向选手开放，无法获得 R/V/S 分项。

## 第四次提交故障复盘与下一轮方案

- 2026-12-09 在 Playground 提交详情和历史列表检查 attempt `151064`。详情显示“未出分”，无 ARMI 编号；展开错误详情后，Harbor 日志显示 verifier return code 125、`lbg exec poll failed permanently` 与 sandbox `ConnectRefused`。平台对未出分的解释为没有可读结构化原因，建议查看执行日志或询问赛事组。
- 归因：当前证据指向评测沙箱启动/轮询故障；没有运行输出、R/V/S 分项或可定位的 Skill 行为问题。不得把该轮当作 1.3.0 的评分反馈，也不得据此叠加内容启发式。
- 下一轮验证目标：在同一个不可变 Skill commit `8c60103` 和同一提交包上，仅验证平台评测链是否恢复。保持作品变量不变，避免把基础设施重试和作品优化混为一项。
- 用户明确要求继续提交后，已用同一不可变 commit 与 bundle 建立 attempt `151822`，不改动 Skill 内容，避免把平台恢复验证和写作逻辑变化混淆。
- attempt `151822` 初始为 `queued / awaiting_receipt`，后续查询为 `received / evaluating`；job `122073`，尚无 Harbor 分数或运行反馈，`workerReceivedAt` 仍为空。
- API 响应的 quota 字段为 `used=4/5`、`countsTowardQuota=false`，并返回 `admitted=true`。遵循页面规则保守处理，不再创建新 attempt。
- 本地 trace validate 通过，原 bundle SHA-256 与原始记录一致；正式重提复用了原 package，不使用重新打包的 dry-run 文件。
- 评分结果到达前不改内容逻辑；若成功评分，从 v1.3.0 作为基线按具体反馈优化。若再次发生 verifier 故障，保留已有三次有效评分中的最佳基线，不追加启发式。
