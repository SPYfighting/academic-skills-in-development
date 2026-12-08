# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 说明 |
|-|-|-|-|-|
| 2026-12-08 07:12 | 150516 | 53 | scored / partial | 首次 Harbor 提交；bundle SHA-256 `373adcfaa53bb2cc7a1de047701a4a73c8c40d0f97ccf36e53b89c60776ca38e`；配额 1/5；Skill commit `f42406dba6a424f999b545af545cc046d3649403` |
| 2026-12-08 09:50 | 150662 | 58.33 | scored / partial | 第二版 Harbor 提交；bundle SHA-256 `137dba89c4394019077c76e01d77e53718f0dbf79c2305ddec36e53f8ba086f9`；配额 2/5；Skill commit `97e9cda` |
| 2026-12-08 13:27 | 150916 | 58.33 | scored / partial | 第三版 Harbor 提交；bundle SHA-256 `65f0076c8efdfdffd5081867548112868051ffd2e84296f2958ae1dee5f3758e`；配额 3/5；Skill commit `c38914d`；tag `faithful-rewrite-v1.2.0` |
| 2026-12-08 14:51 | 151064 | 待评分 | submitted / evaluating | 第四版 Harbor 提交；bundle SHA-256 `fb802956d02b9949e388184fd0612fecd1b2de888c926d7ece1ef625c664e132`；配额 4/5；Skill commit `8c60103`；tag `faithful-rewrite-v1.3.0` |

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
