# v2 验证记录

日期：2026-12-10。对象：`outputs/v2/submission/`。本记录只陈述本会话实际执行；没有平台提交、dry-run、git 命令或图像模型调用。

## 1. 输入阅读与 v1 审计

已阅读根 `AGENTS.md`、`resources/task.md`、`resources/challenge.json`、`resources/config.json`、`attempts.md`、`work/方案地图.md`，以及 v1 的 `discover_case.py`、`validate_config.py`、`build_result.py`、`qa.py`、`selftest.py`、`package_qa.py`、`contract.py`、`schema_check.py` 和 `references/` 三个参考文档；同时阅读入口、README、SUBMISSION、NOTICE、REVIEW、schema 与合成 fixture。

题目根目录的 `AGENTS.md` 读取结果为 **not found**；仅发现本题工作仓库副本内的通用 `AGENTS.md`，未把它误当题目专属规则。根规则与题面继续作为约束。

v1 审计结论：内容冻结、素材—对象—图/节点映射、样式继承、SVG/PNG/契约 QA 完整，但流程在所有模型调用后才统一写 runs/result；900 秒内若后段中断，已完成图可能尚未形成部分结果。v1 的 `build_result.py` 会在 completed 图集合不全时降级，但没有逐图持久化执行器，也不要求显式 `model_call` 记录。v2 只针对这一执行变量。

## 2. v1 基线复跑

工作目录：本题根目录。实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/submission/scripts/selftest.py --work "$PWD/work/v2-test-results/v1-baseline"
```

结果：exit 0；`ok=true`、`model_calls=0`、`positive_figures=3`、`positive_checks=100`。原七项故障注入和合成运行保护全部通过；包检查 `ok=true`。

证据：

- `work/v2-test-results/v1-baseline/summary.json`
- `work/v2-test-results/v1-baseline/positive-qa-pass.json`
- `work/v2-test-results/v1-baseline/selftest.log`
- `work/v2-test-results/v1-baseline/package-qa.json`

数字差异说明：v1 历史 `work/test-results/summary.json` 记录 33 文件、105510 字节；本次对当前 v1 工作副本复跑为 **35 文件、107539 字节**，仍通过。未修改 v1，也不把历史包数字冒充本次实测；现有证据不能归因这两个记录时点的文件差异。

## 3. v2 开发中与最终全量回归

开发检查实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v2/submission/scripts/selftest.py --work "$PWD/work/v2-test-results/code-check"
```

exit 0，`ok=true`，`model_calls=0`。最终文档完成后复跑：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v2/submission/scripts/selftest.py --work "$PWD/work/v2-test-results/final"
```

exit 0；结果：

- `ok=true`，`model_calls=0`，`positive_figures=3`，`positive_checks=100`。
- 14 个测试条目全部通过：原 10 个条目 + 1 个三阶段检查点正向条目 + 3 个新完成门负向条目（包计数条目包含在原 10 个内）。
- 包检查现在用 `assert package_report["ok"]` 强制失败，不再只把布尔值写进 summary。

最终证据：`work/v2-test-results/final/summary.json`、`selftest.log`、`positive-qa-pass.json`、`package-qa.json` 和每个子命令日志。

### 3.1 v1 全量回归与故障注入

| 测试 | 最终结果 | 预期检出/行为 |
|-|-|-|
| 三图正向（restyle/replace/add） | 通过 | 100/100 检查通过 |
| 改动保护文本 | 通过 | `protected_text` 失败被检出 |
| 丢节点 | 通过 | `node_count` 失败被检出 |
| 反向边 | 通过 | `edge_semantics:E1` 失败被检出 |
| 缺 PNG | 通过 | `png_valid:fig-c` 失败被检出 |
| 坏样式令牌 | 通过 | `node_mapping:R1` 失败被检出 |
| 坏映射节点数 | 通过 | `config_schemas_and_references` 失败被检出 |
| 缺 result 必需字段 | 通过 | `contract_result_field:style_config` 失败被检出 |
| 合成运行冒充真实 | 通过 | 无本地许可时 `generation_not_synthetic` 失败被检出 |
| 文本包契约 | 通过 | `ok=true` |

这些测试沿用 v1 fixture 和 QA 实现；`qa.py`、`contract.py`、`validate_config.py`、`build_result.py`、`schema_check.py`、`discover_case.py` 均未改。

### 3.2 新增单变量正向测试

日志：`checkpoint_first_figure.log`、`checkpoint_second_figure.log`、`checkpoint_complete_structural.log`。

1. 初始仅 fig-a 有合成 SVG/PNG 和合成记录。检查点写入后：状态 `partial`，`model_calls=0`，`delivered_figure_ids=["fig-a"]`，fig-a 两个文件存在，系列 QA 因后续图缺失而失败。
2. 加入 fig-b 后再次检查点：`delivered_figure_ids=["fig-a","fig-b"]`，状态仍 `partial`；测试直接断言 fig-a SVG/PNG 与首次检查点后的字节完全相同。
3. 加入 fig-c 后：三图结构 QA `ok=true`，`delivered_figure_ids` 为三图；由于全部为合成记录，状态仍为 `partial`、`model_calls=0`、`complete=false`。

这证明逐图落盘和集合记账逻辑，不证明真实模型图片质量或真实预算内完成率。

### 3.3 新增单变量负向测试

| 测试 | 命令预期 | 实际断言 |
|-|-|-|
| `checkpoint_synthetic_success_guard` | exit 1 | 即使三图 QA 全过且传入视觉通过标志，合成记录仍 `partial`、`complete=false` |
| `checkpoint_incomplete_artifact_guard` | exit 1 | 删除 fig-c PNG 后请求成功被拒绝；`png_valid:fig-c` 失败，状态 `partial` |
| `checkpoint_unverified_call_guard` | exit 1 | 故障注入把 fixture 改为非合成外观但删除 `model_call`；即便视觉标志与结构 QA 通过，`model_calls=0`、无 real completed 图、状态 `partial` |

第三项是明确的欺诈记录故障注入，不是实际模型调用，也没有被测试当成有效真实运行。

## 4. 代码差异范围

用 Python 对 v1/v2 相对路径、字节数和 SHA-256 做比较，报告：`work/v2-test-results/package-diff.json`。

- 新增 2 个：`scripts/checkpoint.py`、`CHANGELOG.md`。
- 修改 9 个：`scripts/selftest.py`（新测试与包失败断言）、`scripts/package_qa.py`（仅 v2 期望 URL）、`SKILL.md`、`references/model-call.md`、`README.md`、`SUBMISSION.md`、`NOTICE.md`、`docs/REVIEW.md`、`GITHUB_URL.txt`。
- 删除 0 个；其余 26 个文件 SHA-256 与当前 v1 相同。
- 特别是两个 schema、`contract.py`、`qa.py`、`validate_config.py`、`build_result.py`、`discover_case.py`、`schema_check.py`、内容/样式规则、SVG 合约和所有合成科学 fixture 未改。

`GITHUB_URL.txt` 第一行精确为：

```text
https://github.com/SPYfighting/academic-skills-in-development/tree/figure-series-v2.0.0/skills/consistent-scientific-figure-series
```

文件只有这一行；v1 也没有第二行，因此“第二行一致”按两者均为空/不存在处理。

## 5. 严格包审计

独立执行内置包审计：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v2/submission/scripts/package_qa.py --root outputs/v2/submission --report "$PWD/work/v2-test-results/final-package-qa.json"
```

exit 0，`ok=true`，无 errors。另用独立 Python 遍历、UTF-8 解码、NUL/类型/凭证模式/正式结果和图像扩展/符号链接检查，exit 0。证据：`work/v2-test-results/independent-package-audit.json`。

| 项目 | 实测 | 上限/要求 | 结果 |
|-|-|-|-|
| 文件数 | **37** | ≤50 | 通过 |
| 总字节 | **131644 bytes**（约 128.56 KiB） | ≤2097152 bytes（2 MiB） | 通过 |
| 最大文件 | `scripts/selftest.py`，**17048 bytes** | ≤512000 bytes（500 KiB） | 通过 |
| UTF-8 文本 | 37/37 | 全部 | 通过 |
| 符号链接 | 0 | 禁止 | 通过 |
| 二进制/NUL/PNG/PDF/pyc/zip | 0 | 禁止 | 通过 |
| 凭证模式/个人绝对路径 | 内置检查 0；独立凭证检查 0 | 禁止 | 通过 |
| 预生成 `result.json`/正式答案 | 0 | 禁止 | 通过 |
| Python/JSON/SVG 语法、frontmatter、SUBMISSION 三标题 | 全过 | 必须有效 | 通过 |
| 内容树 SHA-256 | `35d58e1c2b3b59ec2f9541923ae3600e007a037669aa2590a34ab8a538dcd510` | 审计标识 | 已记录 |

包内仅有明确标注的手写合成示例，不是正式答案；临时 PNG 全部写在 `work/v2-test-results/`，未进入候选包。

## 6. 真实模型、官方资源与平台状态

- **实际图像模型调用：0。** 本会话没有调用 `generate_image` 或任何 Harness 生图工具，没有真实草稿、真实模型名称/请求 ID、真图视觉检查或科学语义验证。
- 所有 PNG 都是测试代码生成的结构有效合成图；所有模型质量、900 秒内完整交付提升、真实调用记录链路和 v2 分数均 **未验证**。
- 官方固定案例包仍未获得；已知此前下载受 Vouch 凭据限制失败，本会话未绕过认证、未访问隐藏案例。
- 未平台提交、未 dry-run、未消耗剩余配额；v1 配额仍按 1/5、剩 4 次。未执行任何 git 命令，未验证 v2 tag 是否公开部署或 URL HTTP 状态。

## 7. 回滚条件

若真实运行出现检查点 IO/QA 开销导致预算恶化、合法完整真实系列被误拒、`result.checkpoint` 与案例消费者冲突，或平台分数回退且无新可检验解释，回到 v1 `0879f77b362ee41437740626076ac3015f8f3cb2` / `figure-series-v1.0.0`。本地任一原回归失效、缺图可成功、合成计数非零或包审计失败，也立即停止候选并回滚；不同时修改样式/映射掩盖问题。
