# v4 验证记录

日期：2026-12-10。环境：Python 3.12.14，Darwin arm64。对象：`outputs/v4/submission/`。全部执行均为本地合成案例或静态只读检查；未平台提交、未 dry-run、未执行任何 git 命令。

## 1. 输入、基线与复制审计

已读取根 `AGENTS.md`、`resources/task.md`、`attempts.md`、v2/v3 优化方案与验证记录，以及 v3 提交目录全部 25 个文件（实现、测试、文档、示例和文本资源）。题目根部无独立 `AGENTS.md`，未把仓库工作副本的规则冒充题目规则。

版本事实按本轮给定结果同步：v1 `152497=71.0`，v2 `152664=69.6667`（严格适配/预检假设否定），v3 `153158=71.3333`（当前冠军）。v3 较 v1 只有 +0.3333，Harbor 摘要无分项，不作强因果或广泛提分推断。配额 3/5，本轮不提交并保留最后 1 次。

`outputs/v4/submission/` 由 `cp -R outputs/v3/submission outputs/v4/submission` 创建，复制后 `diff -qr` 无输出。v1/v2/v3 原目录未修改。v4 不含 `prepare_plan` 或 `preflight_plan` 命中，未恢复 v2 严格预检。

## 2. 最终实际命令与回归结果

在题目目录执行：

```bash
python3 -B outputs/v4/submission/tests/test_pipeline.py
python3 -B outputs/v4/submission/tests/test_delivery_audit.py
python3 -B outputs/v4/submission/tests/test_early_failure_contract.py
python3 -B outputs/v4/submission/scripts/validate_submission.py outputs/v4/submission
```

组合命令使用 `set -euo pipefail` 并逐项 `tee` 留痕，全部退出码 0：

| 项目 | 实际结果 | 日志 |
|---|---|---|
| v1 原全回归 | 3/3 通过：发现/契约、清洗证据/不填补、重复运行字节确定性 | `work/v4-test-pipeline.log` |
| v3 新增交付审计回归 | 2/2 通过：完整正例、缺失产物非阻断反例 | `work/v4-test-delivery-audit.log` |
| v4 单变量测试 | 3/3 通过：异常正例、不伪造/确定性反例、合法 v3/v4 全哈希对照 | `work/v4-test-early-failure-contract.log` |
| 自带静态包校验 | `status=ok`，26 文件，130587 bytes，`errors=[]` | `work/v4-validate-submission.log` |

独立包审计确认 `tests/test_pipeline.py` 与 `tests/test_delivery_audit.py` 均和 v3 字节一致，不是改写测试来适配实现。

## 3. 单变量正例：真实错误状态与契约结构保留

新增 `test_positive_early_failure_preserves_status_structure_and_audit_agreement` 对同一有效合成输入指定不存在的计划文件。该故障在案例及契约读取之后、科学执行之前触发。

实际结果：

- v3 与 v4 进程退出码均为 **1**；v3 `result.json.status=null`，v4 为 **`error`**。
- v3 的 `delivery_audit.run_status_observed=null`；v4 为 **`error`**，与最终输出及真实退出状态一致。
- v4 保留 `case_id=synthetic-revision2-demo`、`sources=[]`、`cleaned_data={}`、`artifacts`、`pending_human=[]`、`uncertainties=["Runner failed before completion."]`、实际 `FileNotFoundError` 和未解析字段清单。
- 随附原契约 8 个字段全部保留；其中 `status=error`，不再被循环置空。
- v4 的 `result.unresolved_output_contract_fields=["manual_review","summary"]`，与 `delivery_audit.unresolved_contract_fields` 完全一致。
- 早期失败没有生成 `cleaned/` 或 `quality_report.json`；审计 `delivery_complete=false` 且记录缺失核心产物。预期 artifact 的路径映射不等于文件已交付，存在性以审计为准。
- v3/v4 早期输出都只有 `result.json` 和 `delivery_audit.json`；差异仅在本变量针对的异常结果及其审计观察。

独立复现证据保存在 `work/v4-hash-comparison.json` 的 `early_failure_reproduction`。

## 4. 单变量反例：不伪造科学字段且异常确定性

`test_negative_early_failure_does_not_fabricate_unknown_values_and_is_deterministic` 在合成契约中加入 `case_id` 和必需的 `mechanistic_conclusion`，再以不存在的计划触发早期失败。

实际断言通过：

- `case_id` 与 `status=error` 保留；`mechanistic_conclusion=null`，且列入未解析字段；没有从标签或数据猜科学结论。
- 来源与清洗数据为空，不生成清洗目录、质量报告或替代值。
- `result.json` 与 `delivery_audit.json` 的未解析清单一致，审计观察 `error`。
- 两次独立异常运行的 `result.json`、`delivery_audit.json` 分别字节一致。
- 进程仍退出 1，审计没有变成成功或阻断之外的科学修复机制。

## 5. 合法案例逐文件 v3/v4 对照与科学护栏

新增合法对照测试及独立 Python heredoc 均在同一随附 synthetic minimal case 上分别运行 v3/v4 discovery 和 clean。证据：`work/v4-hash-comparison.json`。

实际结果：

- 两版 discovery/clean 退出码均 0，终端摘要完全相同：`status=partial`、1 source、4 组复核、原契约未解析字段为空、QA 通过、无错误。
- 最终输出均为 **11 个文件**；`added_in_v4=[]`、`removed_in_v4=[]`、`changed_common_files=[]`、`all_v3_files_byte_identical_in_v4=true`。
- 这次合法运行连本变量预期差异也没有：`result.json`、`delivery_audit.json` 及所有科学产物都保持 v3 哈希。
- work 中的 `case_profile.json`、`cleaning_plan.template.json`、`original_snapshot/data.csv` 也逐字节一致；输入运行前后哈希不变。
- 另一次 v4 合法重复运行与首次全部 11 个输出字节一致；原 v1 三项测试中的重复运行测试也通过。

v3/v4 相同的最终输出 SHA-256：

| 文件 | SHA-256 |
|---|---|
| `change_ledger.csv` | `f09992a58e1ab5a1a91781a095ce313021194477dedec3e883d0d8a49f5fde4b` |
| `change_ledger.json` | `d79f8a8040ab2849c2ffaaee9bc96c06310fb98cb447d7c7ef10f92b4dce881e` |
| `cleaned/aggregate.csv` | `1fe41e2e3b53b73834e06af8a714f5167d543fbb232d8dd6a62d49bbb3f301d5` |
| `delivery_audit.json` | `bd64a21b2a47911eb2f982345a077bf3ffe0de3469748bbe368f4ac7ac4ccbf6` |
| `manual_review.json` | `847403ce49694032dbdf6e270824722b85d4ff360609e87551c25ebc86467625` |
| `qa.json` | `0fd53efdc39cdfb961fad207215d8c4cba0bf6d5bed8a99294ffd10439298a3e` |
| `quality_report.json` | `b0b07e2e2b0120249cc6c05830c009e4b29aac83caaafa71e747153563d13e27` |
| `report.md` | `729f5442cab3f5968a505d5e59976c244d1d18fe07f7c9e4368675f8c8d41f1b` |
| `result.json` | `6dd196fff922e8cf11e6607f46614f8d054fc5ee96e4fa6888ebb92f241ac736` |
| `row_lineage.csv` | `e6159744f3c852a01f63e1b4aeb29903cc6fdff42ae4ec1a4d3aff3a1215d7b0` |
| `run.log` | `f9c80338e31be8f420dafcdb9f3def8c5eea06f9e601b5d715e323f245b522b8` |

科学不变量实测：11 行输入、10 行输出；`S-02` sentinel 为空、`S-05` 未知单位为空、`S-06` 非法数值为空；`S-07` 真值 `0`；`S-08/s-08` 冲突两行仍为 `5`、`6`；台账无 imputation/interpolation；全部原契约字段存在；七项 QA 通过。v1 回归另行覆盖 QC 越界、精确重复删除和 Decimal 转换。

## 6. 实现差异与文档同步

实际生成：

- `work/v4-diff-v3.txt`：包级差异；
- `work/v4-clean-diff.txt`：清洗器聚焦 diff。

`clean.py` 唯一代码差异在外层 `except`：删除“先造简字典、再逐契约键置空”的 7 行，改为用已知 case/contract 调用同一个 `Cleaner.build_result`。正常执行、科学函数、`execute`、QA 和退出码逻辑没有变化。`scripts/delivery_audit.py`、`scripts/discover.py`、字段规则、合成数据/字典/工单及原 5 项测试均与 v3 字节一致。

其他包差异仅是新增 `tests/test_early_failure_contract.py`、v4 URL/包校验 URL，以及 README、SKILL、SUBMISSION、CHANGELOG、架构、评审和契约文档同步。`GITHUB_URL.txt` 第一行严格为：

```text
https://github.com/SPYfighting/academic-skills-in-development/tree/research-cleaning-v4.0.0/skills/evidence-preserving-data-cleaning
```

题目根 `README.md` 和 `attempts.md` 已同步 v3 当前冠军分数及 v4 本地候选状态。

## 7. 独立严格包审计

除自带校验外，另以独立 Python heredoc 只读遍历，结果写入 `work/v4-package-audit.json`。逐文件计算大小/SHA-256，检查 UTF-8、NUL/二进制控制字符、符号链接、Python AST、常见 Playground token/private key/Bearer/API key/AWS 凭证模式、正式答案样式文件名、URL 和数量/大小上限。

```json
{
  "status": "ok",
  "files": 26,
  "total_bytes": 130587,
  "max_file": "scripts/clean.py",
  "max_file_bytes": 44124,
  "all_utf8_text": true,
  "python_ast_valid": true,
  "symlinks": 0,
  "credential_matches": [],
  "formal_answer_like_filenames": [],
  "errors": [],
  "tree_sha256": "105fa5b22775900335ff55c67ab326d7dbeba215527896f52c0f8388649e2d18"
}
```

限制核算：26 ≤ 50；最大单文件 44124 bytes ≤ 512000 bytes（500 KiB）；总计 130587 bytes ≤ 2097152 bytes（2 MiB）。全部为 UTF-8 文本，SVG 也是文本；无符号链接、二进制、凭证或正式答案样式文件。包内没有正式三案输出、白板或预生成 `result.json`；只有原有且明确标注 synthetic/not formal 的最小示例。`tree_sha256` 是本地“路径 + 长度 + 文件 SHA-256”清单摘要，不是 ARM bundle SHA。

## 8. 限制与回滚到 v3 的条件

- 未运行组织方三个固定案例，未做基础 Agent 对照，未获得 v4 Harbor 分数；本地通过不能推断正式提分。
- 该修复只覆盖 runner 外层异常。源内空表、坏表头、非法编码等原有 `execute` 错误路径未改；没有新增数据格式或科学规则。
- 若 `case.json` 本身缺失/不可读，无法知道其原契约或真实身份，仍只能使用 `unknown_case` 并记录无契约，不能编补。
- 早期结果中的预期 artifact 引用不证明文件存在；缺失文件由非阻断审计记录，未自动创建。
- 因禁止 git，本轮未发布 `research-cleaning-v4.0.0` tag，未验证目标链接匿名 HTTP 200；未运行平台 dry-run。若将来进入获授权提交流程，这些仍是独立前置事项。
- 若后续复跑出现原回归失败、任何合法 v3/v4 同名输出差异、科学护栏破坏、审计阻断、未知科学值被填造、异常/合法运行不确定或包审计失败，**v4 不提交并整版回滚到 `outputs/v3/submission/`**。
