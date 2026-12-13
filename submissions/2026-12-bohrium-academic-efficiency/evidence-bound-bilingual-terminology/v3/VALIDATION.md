# v3 聚焦验证记录

## 1. 基线与唯一变量

- 包：`outputs/v3/submission/`；目标 tag：`evidence-bound-bilingual-terminology-v1.2.0`；`GITHUB_URL.txt` 已更新。v1/v2 目录均保留。
- 用户给定：v2 attempt `159328` = 81，v1 = 80；v2 commit `63337de2ce2452c374f43e68d104814ccaa6d0f1`。本轮未提交、未评分。
- 唯一变量：六个已 collected 术语的规范中文名独立中文文献证据。未增删术语，未改中文名、英文名、定义、使用边界、领域或 C03 维护决策；T007 继续 pending/missing。

## 2. 每术语中文证据状态

| ID | 中文名 | 状态 | 直接证据 | DOI |
|---|---|---|---|---|
| SCTI-T001 | 批次效应 | `direct_chinese_usage` | E001C，潘多综述 §1.1 | [10.7507/1001-5515.202104073](https://doi.org/10.7507/1001-5515.202104073)（复用并复核） |
| SCTI-T002 | 数据整合 | `direct_chinese_usage` | E002B，潘多综述引言 | [10.7507/1001-5515.202104073](https://doi.org/10.7507/1001-5515.202104073)（复用并复核） |
| SCTI-T003 | 整合锚点 | `direct_chinese_usage` | E003E，李春雨等 §1.3 | [10.12289/j.issn.2097-4345.24290](https://doi.org/10.12289/j.issn.2097-4345.24290)（新增） |
| SCTI-T004 | 细胞聚类 | `direct_chinese_usage` | E004E，蒋维康/王劲贤中文摘要 | [10.15888/j.cnki.csa.009638](https://doi.org/10.15888/j.cnki.csa.009638)（新增） |
| SCTI-T005 | 标记基因 | `direct_chinese_usage` | E005D，许涛等中文摘要 | [10.16571/j.cnki.1008-8199.2020.07.008](https://doi.org/10.16571/j.cnki.1008-8199.2020.07.008)（新增） |
| SCTI-T006 | 细胞类型注释 | `direct_chinese_usage` | E006E，袁佳欣/刘宏德中文摘要及关键词 | [10.12113/202402008](https://doi.org/10.12113/202402008)（新增） |

六个规范名均直接出现在实际读取的中文短引中；0 项工作译名。新增 4 个真实 DOI、4 条 `zh_name` 证据。潘多 E003C 仅改标 `zh_alias`，E004C 仅改标 `zh_context`，不再把“锚点”或“细胞聚类在一起”强行当作完整规范名证据。完整短引、locator、阅读范围见 `work/中文证据摘要.md`、`sources.json`、`evidence.json`。

## 3. 真实 C02/C03 链与回归

- C02 公开 `input.json`、首轮 `curation.json` 和 `raw-output/` 全部文件与 v2 **逐字节相同**；原 raw 五哈希绑定仍通过。v3 将 4 个来源、4 条证据、2 项证据范围修正和 6 项名称状态修订放入同一 post-raw `revision-requests.json`，由 `scripts/terminology.py` 实际构建 final，而非手改 final。
- C03 首次 raw 继续从已保存 run-log/result 恢复证据，未伪称重跑；raw 15 changes、final 16 changes，6 项请求、1 个术语合并和 1 个同 DOI 来源入口合并均保持。C03 五件核心 JSON 和输入与 v2 逐值相同。
- C01 五件核心 JSON 和输入与 v2 逐值相同。

实际执行 `python work/run_public_v3.py`，汇总 `work/public-run-result-v3.json`：

| 环节 | collected | pending | 独立来源 | 证据 | changes | QA 错误 |
|---|---:|---:|---:|---:|---:|---:|
| C03 raw + 独立 QA | 6 | 1 | 5 | 21 | 15 | 0 |
| C03 final + 独立 QA | 6 | 1 | 5 | 21 | 16 | 0 |
| C01 回归 + 独立 QA | 4 | 1 | 4 | 14 | 7 | 0 |
| C02 中文证据 final + 独立 QA | 6 | 1 | 9 | 25 | 26 | 0 |

报告：`work/C03-maintenance/qa-raw-v3.json`、`work/qa-C03-v3.json`、`work/qa-C01-v3.json`、`work/qa-C02-v3.json`。各有 1 个 pending 警告，表示学术补证未完成，不是结构错误。

## 4. 聚焦自测

实际执行 `python work/run_selftest_v3.py`：最终 **20 运行、20 通过、0 失败**，Windows Python 3.9.13；报告 `work/selftest-v3.json`。

覆盖：六项完整中文名—证据精确匹配、4 个新增 DOI、v2 名称/定义/边界不变、C02 raw 不变及哈希、变化账本、潘多覆盖边界、C01/C03 回归、确定性重建；反例覆盖缺少完整中文名、工作译名未标记、短引篡改和同 DOI 重复，均失败闭合。初次自测仅因测试脚本把 trace 最低事件数误写为 23（当时实际 22）出现 1 个测试断言失败；修正该测试计数断言后复验 20/20，通过，不涉及包内科学内容修改。

## 5. 当前 trace 与 shared preflight

- 当前轨迹：`work/traces/v3.jsonl`，23 条记录，8 个公共 raw/final/回归构建与 QA 命令；本地 `work/trace-validation-v3.json` 为 `valid=true`、0 错误，最终自测事件为 20/20 通过。
- 已实际执行 WSL 官方 `playground trace validate`：`valid=true`、`jsonl_events=23`、`usable_events=23`。这不是 dry-run 或平台提交。
- 已实际执行 shared `bohrium/helpers/preflight_pkg.py ... --smoke`：`work/preflight-v3.json` 为 **ok=true、0 errors、0 warnings、50 files、397320 bytes**；只读包副本、初始空工作目录冒烟退出 0，`result.json` 含有效 `outputs`。
- 包内仍为 50 个既有文件，无新增重复夹具、无 `__pycache__`；新增过程文档和脚本只在 `work/`。

## 6. 边界

直接中文用法只证明规范名在已读中文来源中出现，不证明译名偏好、完整定义/边界或专家共识。E004E/E005D/E006E 为摘要证据，E003E 为已读正文小节证据；均不声称阅读全文。结构 QA 不替代专家语义审核。无公平 A/B，不声称质量、效率、稳定性或分数增益；未执行 Git、公开发布、匿名 URL 验证、dry-run 或平台提交。
