# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 说明 |
|-|-|-|-|-|
| 2026-12-08 07:12 | 150516 | 待评分 | submitted / evaluating | 首次 Harbor 提交；bundle SHA-256 `373adcfaa53bb2cc7a1de047701a4a73c8c40d0f97ccf36e53b89c60776ca38e`；配额 1/5；Skill commit `f42406dba6a424f999b545af545cc046d3649403` |

## 提交前检查

- `playground trace validate`：通过，503 个 JSONL 事件、223 个可用事件。
- `playground submit --dry-run`：通过，238 个轨迹步骤；关闭自动技能推断，避免夹带无关 Skill。
- 提交包：10 个 UTF-8 文本文件，53,949 bytes；无二进制、无凭证。
- GitHub 公共 API 未登录访问：HTTP 200。
- 本地回归：9 目标合成案例、34 条保真记录、0 自动检查错误；4 类失败路径通过。
- 官方 P01 Word 未包含在公开下载中，已在 `P01_RUN_RECORD.md` 如实记录。
