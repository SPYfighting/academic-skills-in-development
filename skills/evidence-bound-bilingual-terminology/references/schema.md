# 数据与关联契约

版本：`1.3.0`。所有文件为 UTF-8 文本；JSON 使用对象包裹列表，以保留案例和统计元数据。

## 输入快照

`input.json` 是运行前冻结的公开任务。C02 只保存领域、概念主题和来源短摘录，不提供候选、中英答案、证据关联或修订计划；C01 另含旧表和审核操作。C03 保存不可变旧候选、证据、来源入口和原始维护请求，但不保存最终 `outcome`、`merges`、`source_merges` 或 `revisions`。Agent 实际阅读后独立写 curation，以 `input_sha256` 绑定公共输入；C03 maintenance curation 只记录维护决策，不得替换旧 candidates/evidence，且所有首轮 curation 均不含 `revisions`。首次运行产生 raw 后，Agent 复核 raw 并另写修订请求，以输入、curation、raw terms/changes/run-log 五个哈希绑定所审对象。最终运行通过 `--revision-requests` 应用修订，QA 重算这些哈希并检查 raw stage 和 raw 无修订状态。脚本负责确定性落账与核验，不把候选生成或维护决策伪装成自动文献理解。

## 七件产物

| 文件 | 必要内容与关联 |
|---|---|
| `terms.json` | `terms[]`；每项含 `term_id`、`zh`、`en`、`subfield`、`definition`、`usage_boundary`、`aliases[]`、`evidence_ids[]`、`collection_status=collected`、`review_status`、名称/定义依据和 `merged_term_ids[]`。 |
| `pending.json` | `pending[]`；保留候选 ID、中英文、`reason`、`source_status`、`attempted_scope`、`required_action` 和 `status=pending`。 |
| `sources.json` | `sources[]`；含真实题名、作者、年份、期刊、DOI、`doi_url`、实际入口、来源类型、`access_status`、检索日期/工具、`read_scope` 和带 locator 的短摘录。 |
| `evidence.json` | `evidence[]`；含 `evidence_id`、`term_ids[]`、`source_id`、`excerpt_id`、逐字 `quote`、具体 `locator`、`read_scope`、`evidence_type` 和 `supports[]`。 |
| `changes.json` | 新增、审核、保留、修订、术语合并、来源入口合并和维护请求结果；v3/v4 post-raw 证据补充另记 `add_source`、`add_evidence`、`revise_evidence`；v4 T007 的 pending→collected 及名称/定义/边界变化保留 `old_value`/`new_value`；`conservation` 记录组合输入与输出守恒。 |
| `run-log.json` | 实际命令、公开输入/curation/外部修订请求 SHA-256、首轮或修订后阶段、起止时间、Python、依赖、工具、联网边界、原始输出位置、未完成 ID、v4 `pending_resolution`、证据补充计数和 QA 数字。 |
| `summary.md` | 实际范围、收录/待补证/来源/证据/变化数量、逐条关联、限制和无公平 A/B 的声明。 |

`result.json` 是额外的本地/冒烟机器可读摘要，不替代七件产物。

## 标识与状态

- 稳定 ID 采用大写命名空间和连字符，例如 `SCTI-T003`。规范名、别名和历史 ID 不改变概念身份。
- `collected` 只表示整理者收录，不是外部评审结论。
- 来源 `access_status`：`read`、`missing`、`unread`、`access_failed`、`concept_mismatch`。
- 待补证 `source_status`：只允许 `missing`、`unread`、`access_failed`、`concept_mismatch`；若声称 `missing`，不得同时伪造证据链接。
- `abstract_direct` 与 `full_text_direct` 描述实际阅读材料，不代表证据强弱排名。
- `definition_basis=source_backed_paraphrase` 表明定义是依据来源的改写，不是原文。
- `chinese_name_basis` 区分中文文献直接用法与整理者组合翻译；`chinese_name_status` 为 `direct_chinese_usage` 时，必须有链接证据以 `supports` 包含 `zh_name`，且 quote 逐字包含完整规范中文名。仅支持别名的证据标 `zh_alias`，仅支持上下文的标 `zh_context`。无直接证据时标 `working_translation`，并在 basis 明写“工作译名”、保留限制或 pending。

## 合并和守恒

术语合并：`old_term_id → target_term_id`；旧 ID 从活动表移除，但必须出现在目标 `merged_term_ids` 和 `changes.json`，别名与证据不得丢失。

来源合并：`old_source_id → target_source_id`；同一 DOI 的多个入口保留在 `entry_aliases`，`independent_work_count` 不增加。

设输入候选为 C，最终收录为 T，待补证为 P，被合并旧 ID 为 M，必须满足 `C = T ∪ P ∪ M` 且三者互斥。来源入口同样按“规范来源 + 被合并入口”守恒。每项维护请求必须在 changes 中有结果。

## QA 边界

QA 验证引用关联、ID、重复规范名、待补证理由、来源状态、DOI URL、短引确为所存摘录的子串、输入哈希、合并去向、前后值和变化守恒。它不能证明翻译或定义在学术上充分，也不能替代领域专家复核。
