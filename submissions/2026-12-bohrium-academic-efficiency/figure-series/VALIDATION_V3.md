# v3 验证记录

日期：2026-12-10。对象：`outputs/v3/submission/`。本记录只陈述本会话实际执行；没有平台提交、dry-run、git 命令或图像模型调用。

## 1. 输入阅读、复制来源与 v2 归档

已阅读根 `AGENTS.md`、`resources/task.md`、`resources/challenge.json`、`resources/config.json`、`attempts.md`、`work/方案地图.md`、v1 的入口/README/SUBMISSION/REVIEW/NOTICE/references/schemas/全部脚本，以及 v2 假设卡、验证记录、入口与 `checkpoint.py`。题目根目录没有独立 `AGENTS.md`；工作仓库内的仓库规则也已读取。

v3 初始包实际从 **v1 `outputs/submission/`** 复制为 `outputs/v3/submission/`，初始 35 文件；不是从 `outputs/v2/submission/` 复制。v2 原包保留在 `outputs/v2/submission/` 归档，attempt `153161` 的 **64.0/100** 与相对 v1 **−0.75** 已同步到记录。v3 不含 `scripts/checkpoint.py`、`result.checkpoint` 或 v2 的真实产物/调用/视觉复核完成门。

## 2. 单变量实现审计

唯一执行变量：已有可编辑 SVG 的最终构建改为**源 SVG 保留式样式统一**。源 SVG 是语义/几何权威，模型草稿只作视觉参考；`restyle` 用原源，`replace` 用替换源，`add` 仅用案例提供的新内容/源图。没有可编辑 SVG 的 add/replace 保留 v1 各自权威来源的重建路径。

新增 `scripts/source_svg_style.py`：

- 复制源 XML 树并只设置既有元素的 palette/typography/stroke 表现属性；源文件不改。
- 源—输出逐元素比较标签、子元素数量/顺序、text/tail、全部属性；仅样式白名单可新增/删除/改变。
- 对 `style` 内联声明也执行白名单差异检查，新增/改变 `display` 等非允许属性会失败。
- 另行核对节点 id、边 id、XML id 和文本清单；`--check` 对最终 SVG 只审计、不修改。
- 不调用模型、不生成 PNG、不修改 model_calls；真实模型调用与记录要求仍是 v1 原文。

`scripts/selftest.py` 只新增上述变量的正负测试；`scripts/package_qa.py` 只更新必需的 v3 URL。其余代码变化为入口/参考/评审说明。v1 核心脚本 `qa.py`、`contract.py`、`validate_config.py`、`build_result.py`、`discover_case.py`、`schema_check.py` 的 SHA-256 均与 v1 相同。

## 3. v1 基线全量复跑

工作目录：本题根目录。实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/submission/scripts/selftest.py \
  --work "$PWD/work/v3-test-results/v1-baseline"
```

exit **0**；`ok=true`、`model_calls=0`、`positive_figures=3`、`positive_checks=100`。原七项故障注入与合成运行保护全部通过；包检查通过（当前 v1 工作副本 35 文件、107539 bytes）。

证据：`work/v3-test-results/v1-baseline/summary.json`、`positive-qa-pass.json`、`selftest.log`、`package-qa.json`。

## 4. v3 最终全量回归

实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v3/submission/scripts/selftest.py \
  --work "$PWD/work/v3-test-results/final"
```

exit **0**；`ok=true`、`model_calls=0`、3 图、`positive_checks=100`、`source_preservation_positive=1`、`source_preservation_negative=6`。18 个 summary 测试条目全部通过（原 10 个 + 源保留正向 + 原 100 项 QA 兼容 + 6 个源篡改负例）。

### 4.1 原 v1 100 项与八类故障/保护

| 测试 | 结果 | 实测检出/行为 |
|-|-|-|
| 三图正向（restyle/replace/add） | 通过 | **100/100** 检查通过 |
| 保护文本改变 | 通过 | `protected_text` 失败被检出 |
| 节点丢失 | 通过 | `node_count` 失败被检出 |
| 边反向 | 通过 | `edge_semantics:E1` 失败被检出 |
| 缺 PNG | 通过 | `png_valid:fig-c` 失败被检出 |
| 错样式令牌 | 通过 | `node_mapping:R1` 失败被检出 |
| 映射节点数不一致 | 通过 | `config_schemas_and_references` 失败被检出 |
| 缺 result 必需字段 | 通过 | `contract_result_field:style_config` 失败被检出 |
| 合成运行冒充真实 | 通过 | 无本地许可时 `generation_not_synthetic` 失败被检出 |

### 4.2 新增源保留正向测试

日志：`work/v3-test-results/final/source_style_positive.log`、`source_style_positive_check.log`、`source_style_full_series_qa.log`；报告：`source-preserving/edit-report.json` 与 `check-report.json`。

测试从合规可编辑 SVG 构造带不同填充/字体的源，实际执行编辑并断言：

- 源文件字节未变，输出与源不同；发生变化的属性仅为 `fill`、`font-family`、`font-size`、`font-weight`、`stroke`。
- 17 个元素、4 个 title/text 文本值、节点 `R1/C1`、边 `E1` 和 7 个 XML ID（`arrow/title/layer-edges/edge-E1/layer-nodes/node-R1/node-C1`）保持。
- 几何及全部非样式属性保持；独立 `--check` exit 0。
- 将编辑结果放回三图系列后，未修改的 v1 QA 再次得到 **100/100**。

这证明 XML 值级源保留和原结构兼容，不证明真图美观或科学语义。

### 4.3 新增源保留负向测试

| 故障注入 | 命令预期/实际 | 检出错误 |
|-|-|-|
| `Reactor` 改为 `Changed` | exit 1 / 1 | `text changed` |
| `data-node-id=R1` 改名 | exit 1 / 1 | `protected attribute changed: data-node-id` |
| 边 source/target 对调 | exit 1 / 1 | `protected attribute changed: data-source` |
| `id=node-R1` 改名 | exit 1 / 1 | `protected attribute changed: id` |
| 节点 `x=60` 改为 `61` | exit 1 / 1 | `protected attribute changed: x` |
| 给节点加入 `style=display:none` | exit 1 / 1 | `forbidden inline style change: display` |

所有负例均使用 `--check`，没有把篡改文件当成有效产物。对应 JSON 与日志在 `work/v3-test-results/final/source-preserving/` 和最终目录根部。

## 5. v1→v3 精确差异

用 Python 对相对路径与 SHA-256 比较，报告：`work/v3-test-results/package-diff.json`。

- 新增 2 个：`scripts/source_svg_style.py`、`CHANGELOG.md`。
- 修改 11 个：`scripts/selftest.py`、`scripts/package_qa.py`（v3 URL）、`SKILL.md`、`README.md`、`SUBMISSION.md`、`NOTICE.md`、`docs/REVIEW.md`、三个 references、`GITHUB_URL.txt`。
- 删除 0 个；其余 **24** 个文件与 v1 SHA-256 相同，包括两个 schema、全部科学 fixture、六个核心脚本、LICENSE 和示例图。
- `v2_checkpoint_absent=true`、`v1_core_scripts_unchanged=true`。

`GITHUB_URL.txt` 只有一行，已核对精确为：

```text
https://github.com/SPYfighting/academic-skills-in-development/tree/figure-series-v3.0.0/skills/consistent-scientific-figure-series
```

未执行网络部署验证，不声称 tag 已公开可访问。

## 6. 严格包审计

最终自测内部执行 `package_qa.py`，exit 0、`ok=true`、无 errors。另用独立 Python 遍历所有文件/目录并严格 UTF-8 解码，检查扩展名、NUL/二进制魔数、符号链接、凭证/个人绝对路径模式、预生成 `result.json`、单文件/总大小并计算内容树哈希。独立审计 exit **0**。

证据：`work/v3-test-results/final/package-qa.json`、`work/v3-test-results/independent-package-audit.json`。

| 项目 | 实测 | 上限/要求 | 结果 |
|-|-|-|-|
| 文件数 | **37** | ≤50 | 通过 |
| 总字节 | **137494 bytes**（约 134.27 KiB） | ≤2097152 bytes | 通过 |
| 最大文件 | `scripts/selftest.py`，**14799 bytes** | ≤512000 bytes（500 KiB） | 通过 |
| UTF-8 文本 | **37/37** | 全部 | 通过 |
| 符号链接 | **0** | 禁止 | 通过 |
| 二进制/NUL/PNG/PDF/ZIP/ELF | **0** | 禁止 | 通过 |
| 凭证模式/个人绝对路径 | **0** | 禁止 | 通过 |
| 预生成 `result.json`/正式答案 | **0** | 禁止 | 通过 |
| Python/JSON/SVG 语法、frontmatter、SUBMISSION 三标题 | 全过 | 必须有效 | 通过 |
| 内容树 SHA-256 | `99984baaa1a847053f7cd71017f8020c3e9f7e86d15f5175f34c47e7f0eb9d5d` | 审计标识 | 已记录 |

包内只有明确标注的手写合成示例，不是正式答案；临时 PNG 全部写在 `work/v3-test-results/`，未进入候选包。

## 7. 真实调用状态与未验证边界

- **实际图像模型调用：0（model_calls=0）。** 本会话没有调用 `generate_image` 或 Harness 生图工具，没有真实模型草稿、真实模型名称/请求 ID 或真图视觉复核。
- 本地没有解析到官方 Harness 的图像工具/`environment/resources.yaml` 运行上下文；真实模型执行路径因此**未验证**。没有把通用工具可用性冒充本题 Harness 已完成调用。
- 所有 PNG 都是测试代码生成的结构有效合成图；模型质量、科学语义、900 秒内完整交付、隐藏案例表现和 v3 分数均**未验证**。
- 官方固定案例包仍未获得；此前已知下载受 Vouch 凭据限制，本会话未绕过认证、未访问隐藏案例。
- 严格源编辑器只支持带所需语义标注/图层、无 DTD/实体依赖的可编辑 SVG；普通/栅格源不能靠该变量自动变成合规图。XML 序列化可能规范前缀/空元素形式，不能据此声称原始字节完全一致。
- 未平台提交、未 dry-run、未消耗第 3 次配额；当前已用 2/5。本轮候选制备本身不扣次数，若之后提交第 3 次，仍保留 2 次。
- 未执行任何 git 命令，未验证 v3 tag 是否公开部署或 URL HTTP 状态。

## 8. 回滚 v1 条件

任一原 100 项/八类测试回归，源保留正负测试失败，文字/节点/边/ID/几何/非样式属性变化未被拒绝，真实调用被减少或伪造，add/replace 权威来源改变，或严格包审计失败，立即停止候选并回到 v1。真实 Harness 中若严格源保留导致合法案例无法完成、预算明显恶化、可见内容丢失/科学错误，或 v3 平台得分低于 **64.75**，也回滚 v1 `0879f77b362ee41437740626076ac3015f8f3cb2` / `figure-series-v1.0.0`，不叠加 v2 门控或其他改动掩盖回退。
