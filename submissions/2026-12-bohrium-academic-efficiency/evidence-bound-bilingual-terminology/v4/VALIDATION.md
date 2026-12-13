# v4 聚焦验证记录

## 1. 冠军基线、唯一变量与 T007 最终状态

- 已先更正 `attempts.md`：v3 attempt `159605` / job `129766` = **84 final**，较 v2 attempt `159328`=81 **+3**，为当前冠军；v1=80，配额 **3/5**。
- v4 从 `outputs/v3/submission/` 完整分支到 `outputs/v4/submission/`；目标 tag `evidence-bound-bilingual-terminology-v1.3.0`。v1–v3 保留，未 Git、未提交平台。
- 唯一变量仅为原 pending `SCTI-T007`。实际定义、映射和实例证据充分，最终为 **collected**；规范名“细胞本体标识符 / Cell Ontology identifier”，别名保留原“细胞类型本体标识符 / cell type ontology identifier”。
- 主要 DOI：[10.1002/imo2.70064](https://doi.org/10.1002/imo2.70064)（CellOntologyMapper 原始论文及官方中文配套材料）；[10.1038/s41597-026-07173-8](https://doi.org/10.1038/s41597-026-07173-8)（Cell Ontology 权威综述）。
- 中文完整规范名未在已读中文材料中逐字出现，故 `chinese_name_status=working_translation`，basis 明写“工作译名”；E007B 只标 `zh_context`，没有伪造 `zh_name`。T007 有 E007A–E007E 五条证据，含短引、locator、阅读范围和 `CL:0002063` 实例。真实检索式、负结果与访问限制见 `work/v4-检索摘要.md`。

## 2. raw/post-raw 维护链与不变性

- C02 公开 `input.json`、首轮 `curation.json` 和 `raw-output/` 全部文件与 v3 **逐字节相同**；首轮 raw 仍是 6 collected / 1 pending，不事后改写历史。
- v4 只在既有五哈希绑定的 `revision-requests.json` 中追加 2 个来源、5 条证据和 `REV-C02-V4-007`。构建器实际生成 final；`changes.json` 保存 status 从 pending 到 collected、名称/定义/边界等 old/new。
- `run-log.json`：`script_version=1.3.0`、`run_stage=post_raw_revision_application`、`pending_resolution=[SCTI-T007 / REV-C02-V4-007]`、`unfinished=[]`，并重算记录 revision 请求哈希。
- 自测逐项比较确认前六个术语与 v3 逐值相同，六份直接中文名称证据不变。C01/C03 输入和五件核心输出与 v3 逐值相同；C03 六项请求、1 个术语合并、1 个同 DOI 来源入口合并及其历史 T007 pending 决策均保留。

## 3. 实际构建与独立 QA

实际执行 `python work/run_public_v4.py`，汇总 `work/public-run-result-v4.json`：

| 环节 | collected | pending | 独立来源 | 证据 | changes | QA 错误 | QA 警告 |
|---|---:|---:|---:|---:|---:|---:|---:|
| C03 preserved raw + 独立 QA | 6 | 1 | 5 | 21 | 15 | 0 | 1 |
| C03 final + 独立 QA | 6 | 1 | 5 | 21 | 16 | 0 | 1 |
| C01 回归 + 独立 QA | 4 | 1 | 4 | 14 | 7 | 0 | 1 |
| C02 T007 final + 独立 QA | **7** | **0** | **11** | **30** | **34** | **0** | **0** |

报告：`work/C03-maintenance/qa-raw-v4.json`、`work/qa-C03-v4.json`、`work/qa-C01-v4.json`、`work/qa-C02-v4.json`。C01/C03 的 1 个警告是各自历史 pending；根 C02 `result.json` 为 `status=success`。

## 4. 聚焦自测

实际执行 `python work/run_selftest_v4.py`：**20 运行、20 通过、0 失败**，Python 3.9.13；报告 `work/selftest-v4.json`。

覆盖：T007 状态/定义/边界/实例、2 个新 DOI、5 条证据及支持范围、前六项逐值不变、C02 raw 字节不变和五哈希绑定、pending→collected 前后值、run-log、C01/C03 回归、确定性重建。反例覆盖：工作译名未标“工作译名”、把 T007 伪装成 direct_chinese_usage、E007D 短引篡改、新 DOI 重复，均失败闭合。

## 5. 当前 trace 与 shared preflight

- 当前轨迹：`work/traces/v4.jsonl`，**23 条记录、8 个公共 raw/final/回归构建与 QA 命令**，含 2 个 T007 DOI 的真实阅读事件和最终 20/20 自测事件。
- 本地 `work/trace-validation-v4.json`：`valid=true`、0 错误、23 records、8 public commands。
- 已实际执行 WSL 官方 `playground trace validate --trace .../work/traces/v4.jsonl`：**`valid=true`、`jsonl_events=23`、`usable_events=23`**。不是 dry-run，未平台提交。
- 已实际执行 shared `bohrium/helpers/preflight_pkg.py outputs/v4/submission --smoke --json work/preflight-v4.json`：**`ok=true`、0 errors、0 warnings、50 files、430158 bytes、max_file_bytes=36452**。
- 冒烟：`smoke.ok=true`、`work_initially_empty=true`、退出码 0，只读包副本/初始空工作目录运行成功，`result.json` 含有效 `outputs`。包内文件数 **50≤50**，无 `__pycache__`。

## 6. 文档与边界

- 已更新根 `README.md`、`attempts.md`，以及包内 `GITHUB_URL.txt`、`README.md`、`CHANGELOG.md`、`SUBMISSION.md`、`SKILL.md`、`references/schema.md`、`references/evidence-rules.md`；七件账本由构建器生成。
- CellOntologyMapper 的 Wiley 全文/PDF 页面遇安全验证，未声称读取出版商全文；英文摘要短引来自同名作者预印本索引，正式 DOI 元数据与中文官方配套 PDF 分别核验。Tan 综述只读所记录章节，中文名直接用法与概念证据严格区分。
- 结构 QA、确定性回归和 trace/preflight 通过不等于专家语义审核或领域全覆盖。无公平 A/B，不声称质量、效率、稳定性或分数增益；v4 没有官方分数。
