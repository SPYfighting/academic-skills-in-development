# v4 验证记录

日期：2026-12-10。环境：macOS / Darwin 25.5.0 arm64，Python 3.12.14。所有命令均从题目根目录执行。未提交平台、未执行 dry-run、未执行任何 git 命令、未请求或重试 Vouch。

## 1. 审计依据与反馈边界

- v3 `command_check()` 先合并 `registry.result_extra` 与标准 result 字段，但全脚本没有读取 `output_contract.required_result_fields`，最终只核对固定外层字段。声明的附加 result 字段缺失时，v3 因而可错误返回 `success`。
- v3 attempt `153155` 已得分 **74.0/100**，较 v2 attempt `152662` 的 72.6667 提高 **1.3333**，为当前冠军；发布提交 `b7719dffd52a547c599db043f69abea86207659f`。Harbor 摘要仍只有通用文本，没有分项；本变量来自代码审计和同输入 A/B，不来自分数反推。
- v4 从 `outputs/v3/submission/` 原样复制 17 个文件后再修改；v3 包本身未改。
- v4 唯一变量是显式 `required_result_fields` 的最终存在性检查；v2 公共契约状态归属和 v3 `result.artifacts` 完整登记均保留。

## 2. 原代表性套件对 v1、v2、v3、v4 的复跑

为让原驱动识别 v4，只对 `work/v2-tests/run_suite.py` 增加 v4 选项；helper 路径和独立输出目录沿用原机制。原 `work/tests/run_representative_tests.py` 及其断言未删改。

实际命令（均用 `set -o pipefail` 保留真实退出码，并 tee 到 `work/v4-tests/`）：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v1
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v2
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v3
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v4
```

四个驱动均退出 **0**，分别输出 `PASS commands=13 assertions=6`，合计 **52 条命令、24 组断言**：

| 目标 | 命令数 | 断言组 | 重复 check 的 result.json SHA-256 |
|-|-:|-:|-|
| v1 | 13 | 6 | `fd1774f0b9f813af1ad62c96d2406f5bd92c1c5a5ee5c386a28379fdca729615` |
| v2 | 13 | 6 | `1ca138022de4d16e11d5d76b84bc3f2988d40b3c94b82fa38db6b484c843e686` |
| v3 | 13 | 6 | `721604a1d9af7e0e3525db1f53001d595cdd7c7908cf46f577d5078485fbb56e` |
| v4 | 13 | 6 | `32045d816d94c354dcf653e01bcb20549ed7d427a8452abdc3b374b8114e24a1` |

六组断言均通过：英文完整链（71 词、2 段、4 条证据）；重复 `check` 字节一致；中文 CJK 计数、阴性结果、边界与待核实问题处理；超长退出 2/`failed`；坏 JSON 退出 2/`unable_to_determine`；伪造/非逐字引文在 `register` 退出 2 且不交付正文。v4 run-record 版本变化使结果哈希不同于 v3，不构成正文或 evidence 差异。

机器记录：`work/v2-tests/{v1,v2,v3,v4}-regression/test-results.json`；逐命令 stdout/stderr 和退出码：对应目录的 `test.log`；本轮控制台副本：`work/v4-tests/{v1,v2,v3,v4}-regression-console.log`。

## 3. v2 公共契约套件对 v2、v3、v4 的复跑

`work/v2-tests/run_contract_ab.py` 只增加 v4 可选目标；无参数仍运行原 v2 路径，v3/v4 使用独立输出和日志。原始中英合成材料与断言保持不变。

实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py v3
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py v4
```

三个驱动均退出 **0**，各输出 `PASS commands=15 assertions=3`，合计 **45 条命令、9 组断言**。本轮实测耗时分别为 0.379s、0.371s、0.387s，只覆盖本地确定性 Python 子进程。

- 英文和中文公共契约输入均复现 v1=`partial`、目标版=`success`，正文和 evidence 完全一致；v4 继续记录公共契约文档路径，`uncertainties=[]`。
- 结构化契约与公共文档都缺失时，v2/v3/v4 均保留明确 warning 和 `partial`，v2 已确认收益未回退。

机器记录：`work/v2-tests/contract-ab-results.json`、`contract-ab-v3-results.json`、`contract-ab-v4-results.json`；完整日志为对应 `.log`；控制台副本位于 `work/v4-tests/contract-ab-{v2,v3,v4}-console.log`。

## 4. v3 产物清单继承套件对 v3、v4 的复跑

`work/v3-tests/run_artifact_manifest_ab.py` 只增加可选目标参数和独立 v4 输出；默认无参数仍执行原 v2→v3 A/B，原断言未删改。

实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v3-tests/run_artifact_manifest_ab.py
PYTHONDONTWRITEBYTECODE=1 python3 work/v3-tests/run_artifact_manifest_ab.py v4
```

两个驱动均退出 **0**，各输出 `PASS commands=12 assertions=4`，合计 **24 条命令、8 组断言**；实测耗时分别为 0.297s、0.304s。

- 附加 `delivery_note.txt` 存在：v2 基线缺口仍复现；v3/v4 均为 `success`，清单与实际三个输出文件完全一致，正文、evidence、71 词计数与 v2 相同。
- 附加文件缺失：v2/v3/v4 均退出 2、`status=failed`；v3/v4 均不伪列缺失项。
- 这同时证明 v3 已验证的 `result.artifacts` 行为在 v4 完整保留。

机器记录：`work/v3-tests/artifact-manifest-results.json` 与 `artifact-manifest-v4-results.json`；完整日志为对应 `.log`；控制台副本位于 `work/v4-tests/artifact-manifest-{v3,v4}-console.log`。

## 5. 新增唯一变量的正向/负向 A/B

实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v4-tests/run_required_result_fields_ab.py \
  2>&1 | tee work/v4-tests/required-result-fields-console.log
```

驱动退出 **0**：`PASS commands=12 assertions=4 elapsed=0.299s`。合成契约显式要求 `discussion`、`word_count`、`delivery_summary`；所有输出仅写入 `work/v4-tests/required-result-fields/`。

| 场景 | v3 实际结果 | v4 实际结果 | 断言 |
|-|-|-|-|
| `delivery_summary` 缺失 | 退出 0、`success`，QA errors 为空，复现缺口 | 退出 2、`failed`，报告 `Required result fields are missing: delivery_summary.` | 正文、evidence 和产物清单保持一致；v4 不错误成功 |
| 通过 `result_extra` 提供 `delivery_summary` | 退出 0、`success` | 退出 0、`success`，`uncertainties=[]` | 完整 result body、evidence、71 词计数、两项 `result.artifacts` 及 `discussion.md` 字节均与 v3 相同 |

完整逐命令记录：`work/v4-tests/required-result-fields.log`；机器断言：`required-result-fields-results.json`。

**功能验证合计：133 条辅助脚本命令、45 组断言，全部符合预期**（52 + 45 + 24 + 12；24 + 9 + 8 + 4）。包审计、语法、差异范围和独立输出比较另计。

## 6. 无关正文、证据、数值和清单的独立比较

另执行独立 Python 比较，对 v3/v4 的八组同输入输出逐字段核对：代表性中英、公共契约中英、产物存在/缺失、新字段存在/缺失。最终命令退出 **0**，输出：

```text
PASS comparisons=8 unrelated_result_body_evidence_discussion_artifacts_numbers_unchanged=true
```

- 八组 `discussion.md` 均逐字节一致；英文 SHA-256 为 `1a3a3db2b31d722fdf9c612ed0c313c5ceafeb5d0f727ff5fd5392be05e35f52`，中文为 `118ae6a99a7b80c4497c53b940c0c08d759878460458ccd7ddc49f27bdb58f6a`。
- 完整 result body（含 claims、逐字引文、数值、word count 和 artifacts）与外层 evidence 一致；仅公共契约记录中的绝对运行根路径随独立测试目录变化，文档 basename 相同。
- 第一次独立比较使用完整绝对路径做全等断言，因而在公共契约英文例按预期路径差异触发 AssertionError；诊断为 `output_contract_documentation` 的 `contract-ab-v3`/`contract-ab-v4` 根路径差异，不是科学输出或代码回归。随后只对这一运行根路径做 basename 归一化并重跑八组，最终全部通过。原始失败日志保留为 `work/v4-tests/unrelated-output-check.log`，最终日志为 `unrelated-output-check-final.log`。

## 7. 代码、文档和 URL 差异范围

实际执行：

```bash
diff -ru outputs/v3/submission outputs/v4/submission > work/v4-tests/v3-v4.diff
```

`diff` 退出 **1**，表示存在预期差异，不是执行错误。另用 Python 逐文件字节比较，并对运行时脚本执行“移除 v4 新函数和检查块、版本改回 3.0.0 后与 v3 完全相等”的精确断言；该检查退出 **0**：

```text
PASS diff_exit=1 changed_files=10 identical_files=7 runtime_scope=required_result_fields_and_version_only
GITHUB_URL lines=1 trailing_entry_lines_match_v3=true
```

- 运行时代码只新增 `required_result_fields()`、在原有 result 组装后增加缺失字段 error，以及把 run-record 版本改为 4.0.0。result 组装顺序、正文、evidence、字数、公共契约状态、产物发现与清单、来源分类和防御性表达扫描均未改。
- `config.json` 仅版本号改为 4.0.0；删除版本键后与 v3 JSON 完全相等。
- 同步说明：`SKILL.md`、`README.md`、`SUBMISSION.md`、`CHANGELOG.md`、`NOTICE.md`、`docs/REVIEW.md`、`references/contract.md`。
- 其余 7 个文件逐字节相同：`LICENSE`、`docs/example.svg`、`references/evidence-protocol.md`、`references/defensive-review.md`、三个 `examples/minimal_case/` 输入文件。
- `GITHUB_URL.txt` 只有一行，严格为 `https://github.com/SPYfighting/academic-skills-in-development/tree/discussion-drafting-v4.0.0/skills/evidence-bound-discussion`；URL 后行集合与 v3 相同（均为空）。

完整差异：`work/v4-tests/v3-v4.diff`；精确范围检查：`scope-syntax-check.log`。

## 8. 语法、JSON 与最终严格包审计

无字节码 AST 检查覆盖 v4 运行时脚本和五个测试/审计驱动，并解析 `config.json`，退出 **0**：

```text
PASS AST syntax=6 config_JSON=1 bytecode=0
```

实际最终审计命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v4/submission/scripts/discussion_tool.py \
  package-check --root outputs/v4/submission \
  2>&1 | tee work/v4-tests/package-check.log
PYTHONDONTWRITEBYTECODE=1 python3 work/v4-tests/audit_package.py \
  2>&1 | tee work/v4-tests/package-audit.log
```

两条命令均退出 **0**，最终输出：

```text
root=.../outputs/v4/submission files=17 bytes=93854 errors=0
files=17 bytes=93854 max_file_bytes=36879 symlinks=0 errors=0
PASS strict UTF-8/text/count/size/symlink/secret/answer-artifact/URL audit
```

严格数字与内容检查：

- **17 ≤ 50** 个文件；总计 **93,854 ≤ 2,000,000 bytes**；最大单文件 **36,879 ≤ 500,000 bytes**。
- 17/17 均通过严格 UTF-8 解码和允许文本类型检查；无 NUL/二进制、符号链接、非普通文件、缓存、VCS 内容。
- 高置信度 Playground/OpenAI-like/GitHub/AWS/private-key/Bearer 凭证模式均 0 命中。
- 包内无 `result.json`、`discussion.md`、`registry.json`、`evidence_ledger.json` 等正式答案或运行产物；`forbidden_answer_artifacts=[]`。
- 必需入口和说明文件齐全；frontmatter、SUBMISSION 三个标题及 URL 检查通过。
- 逐文件大小和 SHA-256：`work/v4-tests/package-inventory.json`。

## 9. 限制与回滚

- 没有固定 C01—C03 输入、官方 DeepSeek Harness 或 v4 真实模型运行轨迹；本地合成 A/B 不证明官方科学质量、分数或 900 秒模型预算表现。
- v4 是本地候选，没有 attempt id、bundle 或分数；本轮不提交平台，配额仍按 **3/5**。若之后作为第 4 次提交，提交后保留最后 1 次。
- 禁止 git/发布，因此未创建或验证 `discussion-drafting-v4.0.0` 远程 tag，未声称匿名 HTTP 200。发布前需由获授权流程发布并核验链接。
- 只支持精确 `required_result_fields` 键，只检查字段存在；不验证值类型、非空或科学语义，不擅自扩张到任意 `required_fields`、自然语言字段要求或外层字段改造。
- 回滚条件完整列于 `work/v4-优化方案与假设卡.md`：任一继承回归、字段正/负向不符合预期、无关正文/evidence/数值/清单变化、变量外运行差异或包审计失败，均不提交并回到 v3；若正式结果回退，下一版回到 v3 发布提交 `b7719dffd52a547c599db043f69abea86207659f`。
