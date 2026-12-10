# v3 验证记录

日期：2026-12-10。环境：macOS / Darwin 25.5.0 arm64，Python 3.12.14。所有命令均从题目根目录执行。未提交平台、未执行 dry-run、未执行任何 git 命令、未请求或重试 Vouch。

## 1. 审计依据与反馈边界

- v2 `scripts/discussion_tool.py` 的 `required_artifacts()` 收集契约附加文件，`command_check()` 检查其存在性，但 `result_body` 将 `artifacts` 固定为 `['discussion.md', 'result.json']`。代码路径直接表明：附加文件即使存在并通过检查，也不会进入机器可读交付清单。
- v2 attempt `152662` 已得分 **72.6667/100**，相对 v1 attempt `152495` 的 67.0 提高 5.6667；发布提交 `5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`。Harbor 摘要仍只有通用文本，没有分项；本变量来自代码审计和本地 A/B，不来自分数反推。
- 题目根目录没有 `AGENTS.md`；读取该路径实际返回 `not found`。已读取根 `AGENTS.md` 和本题工作仓库的 `work/academic-skills-in-development/AGENTS.md`，未为补齐清单而虚构或新建题目规则文件。
- v3 从 `outputs/v2/submission/` 原样复制 17 个文件后再修改；v2 包本身未改。

## 2. 原 v1/v2 代表性回归对 v1、v2、v3 的复跑

为让原驱动识别 v3，只对 `work/v2-tests/run_suite.py` 增加 `v3` 选项、对应 helper 路径和独立输出目录；原 `work/tests/run_representative_tests.py` 及其断言未删改。

实际命令（均用 `set -o pipefail` 保留真实退出码，并 tee 到对应 console log）：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v1 \
  2>&1 | tee work/v3-tests/v1-regression-console.log
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v2 \
  2>&1 | tee work/v3-tests/v2-regression-console.log
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v3 \
  2>&1 | tee work/v3-tests/v3-regression-console.log
```

三个驱动均退出 **0**，分别输出 `PASS commands=13 assertions=6`：

| 目标 | 命令数 | 断言组 | 重复 check 的 result.json SHA-256 |
|-|-:|-:|-|
| v1 | 13 | 6 | `fd1774f0b9f813af1ad62c96d2406f5bd92c1c5a5ee5c386a28379fdca729615` |
| v2 | 13 | 6 | `1ca138022de4d16e11d5d76b84bc3f2988d40b3c94b82fa38db6b484c843e686` |
| v3 | 13 | 6 | `721604a1d9af7e0e3525db1f53001d595cdd7c7908cf46f577d5078485fbb56e` |

六组断言均通过：英文完整链（71 词、2 段、4 条证据）；重复 `check` 字节一致；中文 CJK 计数、阴性结果、边界与待核实问题处理；超长退出 2/`failed`；坏 JSON 退出 2/`unable_to_determine`；伪造/非逐字引文在 `register` 退出 2 且不交付正文。v3 的 run-record 版本变化使结果哈希不同于 v2，不构成正文或 evidence 差异。

机器记录：`work/v2-tests/{v1,v2,v3}-regression/test-results.json`；逐命令 stdout/stderr 和退出码：对应目录的 `test.log`。

## 3. v2 公共契约套件对 v2 与 v3 的复跑

`work/v2-tests/run_contract_ab.py` 只增加可选目标参数：无参数仍使用原 v2 路径和原日志；`v3` 使用 `contract-ab-v3*` 独立目录/日志，不覆盖默认结果。原始中英合成材料与断言保持不变。

实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py \
  2>&1 | tee work/v3-tests/contract-ab-v2-console.log
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py v3 \
  2>&1 | tee work/v3-tests/contract-ab-v3-console.log
```

结果：

- v2 驱动退出 **0**：`PASS commands=15 assertions=3 elapsed=0.374s`。
- v3 驱动退出 **0**：`PASS commands=15 assertions=3 elapsed=0.373s`。
- 英文和中文公共契约输入均复现 v1=`partial`、目标版=`success`，正文和 evidence 完全一致；v3 继续记录公共契约文档路径，`uncertainties=[]`。
- 结构化契约与公共文档都缺失时，v2/v3 均保留明确 warning 和 `partial`，没有把 v2 已确认的收益回退。

机器记录：`work/v2-tests/contract-ab-results.json` 与 `contract-ab-v3-results.json`；完整日志分别为 `contract-ab.log` 与 `contract-ab-v3.log`。耗时只覆盖本地确定性 Python 子进程，不是模型或官方 Harness 的 900 秒预算测量。

## 4. 新增唯一变量的正向/负向 A/B

实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v3-tests/run_artifact_manifest_ab.py \
  2>&1 | tee work/v3-tests/artifact-manifest-console.log
```

驱动退出 **0**：`PASS commands=12 assertions=4 elapsed=0.313s`。合成契约要求 `discussion.md`、`result.json` 和附加 `delivery_note.txt`，所有输出仅写入 `work/v3-tests/artifact-manifest/`。

| 场景 | v2 实际结果 | v3 实际结果 | 断言 |
|-|-|-|-|
| 附加文件存在 | 退出 0、`success`；实际三个输出文件，但 `result.artifacts` 只有固定两项，缺口复现 | 退出 0、`success`；清单为 `['delivery_note.txt', 'discussion.md', 'result.json']` | v3 清单与实际文件集合完全一致；正文、evidence、71 词计数与 v2 相同 |
| 附加文件缺失 | 退出 2、`failed`，报告缺少 `delivery_note.txt` | 退出 2、`failed`，同样报告缺文件 | v3 未放宽失败路径；清单只有实际交付的 `discussion.md`/`result.json`，不伪列缺失项 |

完整逐命令记录：`work/v3-tests/artifact-manifest.log`；机器断言：`artifact-manifest-results.json`。

**功能回归合计：81 条辅助脚本命令、28 组断言，全部符合预期**（原套件 13×3；公共契约 15×2；新 A/B 12；断言 6×3 + 3×2 + 4）。包审计、语法和差异范围检查另计。

## 5. 代码、文档和 URL 差异范围

实际执行：

```bash
diff -ru outputs/v2/submission outputs/v3/submission > work/v3-tests/v2-v3.diff
```

`diff` 退出 **1**，表示存在预期差异，不是执行错误。另用 Python 逐文件字节比较，并对运行时脚本执行“v2 文本 + 三项指定替换 = v3 文本”的精确断言；该检查退出 **0**：

```text
PASS diff_exit=1 changed_files=10 identical_files=7 runtime_scope=artifact_manifest_and_version_only
GITHUB_URL lines=1 trailing_entry_lines_match_v2=true
```

- 运行时代码：`scripts/discussion_tool.py` 只移除硬编码清单、在原有产物检查后按实际存在性生成清单，并把 run-record 版本改为 3.0.0。必需产物发现、路径/basename 语义、状态规则和失败路径未改。
- `config.json` 仅版本号改为 3.0.0。
- 同步说明：`SKILL.md`、`README.md`、`SUBMISSION.md`、`CHANGELOG.md`、`NOTICE.md`、`docs/REVIEW.md`、`references/contract.md`。
- 其余 7 个文件逐字节相同：`LICENSE`、`docs/example.svg`、`references/evidence-protocol.md`、`references/defensive-review.md`、三个 `examples/minimal_case/` 输入文件。
- `GITHUB_URL.txt` 首行严格为 `https://github.com/SPYfighting/academic-skills-in-development/tree/discussion-drafting-v3.0.0/skills/evidence-bound-discussion`。本地 v2 文件实际只有这一类的首行、**没有第二行**，所以 v3 未新增或改写第二行；URL 后的入口行集合与 v2 完全一致（均为空）。

## 6. 语法、JSON 与最终严格包审计

最终无字节码语法检查实际命令为 Python here-doc，对五个脚本执行 `ast.parse` 并解析 `config.json`，退出 **0**：

```text
PASS AST syntax=5 config_JSON=1 bytecode=0
```

此前一次 `python3 -m py_compile ...` 也退出 0，但按其实际行为生成了五个 `__pycache__/*.pyc`；已逐一核对路径并只删除这五个本轮生成文件及三个空缓存目录。最终审计在该清理之后重新执行，包内无二进制或缓存。

实际最终审计命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v3/submission/scripts/discussion_tool.py \
  package-check --root outputs/v3/submission \
  2>&1 | tee work/v3-tests/package-check.log
PYTHONDONTWRITEBYTECODE=1 python3 work/v3-tests/audit_package.py \
  2>&1 | tee work/v3-tests/package-audit.log
```

两条命令均退出 **0**，最终输出：

```text
root=.../outputs/v3/submission files=17 bytes=87692 errors=0
files=17 bytes=87692 max_file_bytes=36027 symlinks=0 errors=0
PASS strict UTF-8/text/count/size/symlink/secret/answer-artifact/URL audit
```

严格数字与内容检查：

- **17 ≤ 50** 个文件；总计 **87,692 ≤ 2,000,000 bytes**；最大单文件 **36,027 ≤ 500,000 bytes**。
- 17/17 均通过严格 UTF-8 解码和允许文本类型检查；无 NUL/二进制、符号链接、非普通文件、缓存、VCS 内容。
- 高置信度 Playground/OpenAI-like/GitHub/AWS/private-key/Bearer 凭证模式均 0 命中。
- 包内无 `result.json`、`discussion.md`、`registry.json`、`evidence_ledger.json` 等正式答案或运行产物；`forbidden_answer_artifacts=[]`。
- 必需入口和说明文件齐全；frontmatter、SUBMISSION 三个标题及 URL 检查通过。
- 逐文件大小和 SHA-256：`work/v3-tests/package-inventory.json`。

## 7. 限制与回滚

- 没有固定 C01—C03 输入、官方 DeepSeek Harness 或 v3 真实模型运行轨迹；本地合成 A/B 不证明官方科学质量、分数或 900 秒模型预算表现。
- v3 是本地候选，没有 attempt id、bundle 或分数；本轮不提交平台，配额仍按 **2/5**、剩 3 次。
- 禁止 git/发布，因此未创建或验证 `discussion-drafting-v3.0.0` 远程 tag，未声称匿名 HTTP 200。发布前需由获授权流程发布并核验链接。
- 清单正确不代表附加文件内容正确；科学语义仍由执行 Agent 按 Skill 回读。沿用 v2 的 basename 产物语义，本轮没有扩展为嵌套路径改造。
- 回滚条件完整列于 `work/v3-优化方案与假设卡.md`：任一原回归/公共契约行为回退、正向清单仍漏项、负向缺失被静默通过、出现变量外运行差异或包审计失败，均不提交并回到 v2；若正式结果回退，下一版回到 v2 发布提交 `5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`。
