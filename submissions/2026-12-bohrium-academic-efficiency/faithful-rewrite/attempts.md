# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 说明 |
|-|-|-|-|-|
| 2026-12-08 07:12 | 150516 | 53 | scored / partial | 首次 Harbor 提交；bundle SHA-256 `373adcfaa53bb2cc7a1de047701a4a73c8c40d0f97ccf36e53b89c60776ca38e`；配额 1/5；Skill commit `f42406dba6a424f999b545af545cc046d3649403` |
| 2026-12-08 09:50 | 150662 | 58.33 | scored / partial | 第二版 Harbor 提交；bundle SHA-256 `137dba89c4394019077c76e01d77e53718f0dbf79c2305ddec36e53f8ba086f9`；配额 2/5；Skill commit `97e9cda` |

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
