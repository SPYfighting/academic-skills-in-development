# v3 验证记录

日期：2026-12-10。环境：Python 3.12.14，Darwin arm64。对象：`outputs/v3/submission/`。所有执行均为本地合成案例或静态只读检查；未平台提交、未 dry-run、未执行任何 git 命令。

## 1. 输入规则与版本来源

已读取根 `AGENTS.md`、`resources/task.md`、`attempts.md`、`work/v2-优化方案与假设卡.md`、`work/v2-验证记录.md`，并执行 `diff -qr outputs/submission outputs/v2/submission`。本题目录根部被要求的 `AGENTS.md` 实际不存在；`glob **` 只找到 `work/academic-skills-in-development/AGENTS.md`，它属于仓库工作副本，未冒充题目规则文件。

v3 初始化为 `cp -R outputs/submission outputs/v3/submission`，复制后 `diff -qr` 无差异。v1/v2 原目录均未改动。v2 分数按本轮事实基线记录为 69.6667，v1 为 71.0，delta 为 −1.3333；本地验证不解释平台评分细则。

## 2. 最终实际命令与结果

在题目目录执行：

```bash
python3 -B outputs/submission/tests/test_pipeline.py
python3 -B outputs/v3/submission/tests/test_pipeline.py
python3 -B outputs/v3/submission/tests/test_delivery_audit.py
python3 -B outputs/v3/submission/scripts/validate_submission.py outputs/v3/submission
```

最终组合命令使用 `set -o pipefail` 并逐项 `tee` 留痕，全部退出码 0：

| 项目 | 实际结果 | 日志 |
|---|---|---|
| v1 原全回归在 v1 运行 | 3/3 通过 | `work/v3-test-v1-regression.log` |
| 同一原测试文件在 v3 运行 | 3/3 通过：发现/契约、清洗证据/不填补、重复运行字节确定性 | `work/v3-test-v3-regression.log` |
| v3 单变量正负测试 | 2/2 通过 | `work/v3-test-delivery-audit.log` |
| 自带静态包校验 | `status=ok`，25 文件，120118 bytes，`errors=[]` | `work/v3-validate-submission.log` |

`outputs/v3/submission/tests/test_pipeline.py` 与 v1 字节一致；v3 原回归的确定性测试把新增审计文件也纳入两次输出树比较并通过。

## 3. 单变量正向测试与 v1/v3 同输入哈希

新增正例 `test_positive_audit_is_complete_and_all_v1_outputs_are_byte_identical` 实际分别调用 v1/v3 的 `discover.py` 与 `clean.py`，输入均为从随附 `examples/minimal_case/` 复制出的同一合成案例。另用独立 Python heredoc 命令生成完整哈希证据：

```bash
python3 -B - <<'PY' > work/v3-hash-comparison.json
# 复制同一 synthetic minimal_case；分别运行 v1/v3 discover + clean；
# 对两个输出树逐文件 SHA-256；断言仅新增 delivery_audit.json，
# 所有 v1 文件在 v3 同名同哈希、无删除、输入哈希不变。
PY
```

实际结果（`work/v3-hash-comparison.json`）：

- v1/v3 discovery 和 clean 退出码均为 0；两者终端摘要完全相同：`status=partial`、1 个 source、4 组人工复核、契约未解析字段为空、QA 通过、无错误。
- v1 输出 10 个文件，v3 输出 11 个文件；`added_in_v3=["delivery_audit.json"]`，`removed_in_v3=[]`，`changed_common_files=[]`。
- `all_v1_files_byte_identical_in_v3=true`，`input_unchanged=true`。
- 科学不变量：10 行输出；`S-04=21.6`，真值 `S-07=0`，冲突 `S-08` 两行仍为 `5` 和 `6`；状态仍为 `partial`，七项 QA 仍通过。

逐文件 SHA-256（v1 与 v3 完全相同）：

| v1 既有输出文件 | SHA-256 |
|---|---|
| `change_ledger.csv` | `f09992a58e1ab5a1a91781a095ce313021194477dedec3e883d0d8a49f5fde4b` |
| `change_ledger.json` | `d79f8a8040ab2849c2ffaaee9bc96c06310fb98cb447d7c7ef10f92b4dce881e` |
| `cleaned/aggregate.csv` | `1fe41e2e3b53b73834e06af8a714f5167d543fbb232d8dd6a62d49bbb3f301d5` |
| `manual_review.json` | `847403ce49694032dbdf6e270824722b85d4ff360609e87551c25ebc86467625` |
| `qa.json` | `0fd53efdc39cdfb961fad207215d8c4cba0bf6d5bed8a99294ffd10439298a3e` |
| `quality_report.json` | `b0b07e2e2b0120249cc6c05830c009e4b29aac83caaafa71e747153563d13e27` |
| `report.md` | `729f5442cab3f5968a505d5e59976c244d1d18fe07f7c9e4368675f8c8d41f1b` |
| `result.json` | `6dd196fff922e8cf11e6607f46614f8d054fc5ee96e4fa6888ebb92f241ac736` |
| `row_lineage.csv` | `e6159744f3c852a01f63e1b4aeb29903cc6fdff42ae4ec1a4d3aff3a1215d7b0` |
| `run.log` | `f9c80338e31be8f420dafcdb9f3def8c5eea06f9e601b5d715e323f245b522b8` |

v3 唯一新增运行产物的哈希为 `delivery_audit.json = bd64a21b2a47911eb2f982345a077bf3ffe0de3469748bbe368f4ac7ac4ccbf6`。正例还实际断言：8 个原契约字段全部 present/resolved，所有核心/引用产物存在且有 64 位哈希，审计 `delivery_complete=true`、`record_only=true`，没有修改科学状态或 QA。

## 4. 单变量反向测试

`test_missing_artifact_is_recorded_without_blocking_or_mutating_delivery` 在正常 v3 运行后删除临时输出里的 `quality_report.json`，再执行：

```bash
python3 -B outputs/v3/submission/scripts/delivery_audit.py \
  --input <临时合成输入> --output <临时输出>
```

实际断言全部通过：审计进程退出码 **0**；`delivery_complete=false`；`missing_artifacts=["quality_report.json"]`；该文件项 `exists=false`、`error=missing_or_not_regular_file`。调用前后的 `result.json`、`qa.json`、`cleaned/aggregate.csv` 字节完全一致，缺失文件未被自动重建。这证明该变量只记录、不阻断、不修复、不改科学结果。

## 5. 实现与差异范围审计

实际执行：

```bash
diff -qr outputs/submission outputs/v3/submission
diff -qr outputs/v2/submission outputs/v3/submission
diff -u outputs/submission/scripts/clean.py outputs/v3/submission/scripts/clean.py
```

`diff` 因存在预期差异返回 1，无执行错误；结果保存为 `work/v3-diff-v1.txt`、`work/v3-diff-v2.txt`、`work/v3-clean-diff.txt`。

- 相对 v1：科学实现只触及 `clean.py` 的 3 行集成（1 行导入、正常完成与异常结果写盘后各 1 行调用），新增 `scripts/delivery_audit.py` 与 `tests/test_delivery_audit.py`；其余是审计说明、`CHANGELOG` 和目标 URL/校验 URL。`discover.py`、原测试、合成数据、字典、工单、字段规则、workorder schema、统计/QC/单位/重复函数均未改。
- 相对 v2：v2 独有的 `prepare_plan.py` 和 `test_workorder_preflight.py` 不存在于 v3；v3 没有执行前 preflight 调用。全包搜索 `prepare_plan` 无命中；`preflight` 只在 changelog 的否定复盘中出现。
- `GITHUB_URL.txt` 第一行严格为要求的 `research-cleaning-v3.0.0` URL。v1 与 v3 都没有第二行（独立审计均记为 `null`），符合第二行一致。

## 6. 独立严格包审计

除自带校验外，实际用独立 Python heredoc 只读遍历并写入 `work/v3-package-audit.json`：逐文件计算大小/SHA-256，检查 UTF-8、NUL/二进制控制字符、符号链接、Python AST 语法、常见 Playground token/private key/Bearer/API key/AWS 凭证模式、正式答案样式文件名，并检查 URL 两行及数量/大小上限。

```json
{
  "status": "ok",
  "files": 25,
  "total_bytes": 120118,
  "max_file": "scripts/clean.py",
  "max_file_bytes": 44272,
  "all_utf8_text": true,
  "symlinks": 0,
  "credential_matches": [],
  "formal_answer_like_filenames": [],
  "errors": [],
  "tree_sha256": "6b7adcc0503e3a601608012edd3c1363429ccd1cf9307d1a9c06ee64df535118"
}
```

限制核算：25 ≤ 50；最大单文件 44272 bytes ≤ 512000 bytes（500 KiB）；总计 120118 bytes ≤ 2097152 bytes（2 MiB）。全部为 UTF-8 文本，SVG 也是文本；无符号链接、二进制、凭证模式命中。包内没有正式三案输出、白板或预生成 `result.json`；仅保留 v1 原有且明确标注为 synthetic/not formal 的最小示例，未新增任何正式答案。

这里的 `tree_sha256` 是本地“相对路径 + 文件长度 + 文件 SHA-256”清单摘要，不是 ARM bundle SHA。

## 7. 限制与不再提交条件

- 未运行组织方三个固定案例，未做基础 Agent 对照，未获得 v3 平台分数；本地一致性和审计完整性不能推断正式提分。
- 审计只覆盖核心与结果引用的产物，不验证任意未引用文件；存在性/SHA-256 不证明科学规则、单位、QC 或主键正确。审计是 best-effort，额外增加一次线性文件哈希 I/O。
- 因禁止 git，本轮未发布 `research-cleaning-v3.0.0` tag，未验证目标链接匿名 HTTP 200；未运行平台 dry-run。若将来进入获授权提交流程，这些仍是独立前置事项，不在本轮擅自执行。
- 若出现任一原回归失败、v1 既有输出哈希变化、额外非预期产物差异、审计改变状态/退出码/科学值、重复运行不确定、包审计失败，**不再提交 v3，整版回滚 v1**。
- 若没有新的平台证据支持另一可检验假设，不继续加功能或消耗剩余 3 次配额；v2 不回滚复用，v1 冠军保留。
