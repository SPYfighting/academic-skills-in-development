# v5 验证记录

日期：2026-12-09（Asia/Shanghai）
范围：仅 `题目/2026-12学术效率-数据分析-科研数据可视化`；未执行平台提交、dry-run 或任何 git 命令。

## 1. 环境与证据位置

- Python：`/Users/hy/miniforge3/bin/python3`，3.13.13。
- 包版本：pandas 3.0.3、numpy 2.4.6、matplotlib 3.11.0、scipy 1.18.0、Pillow 12.2.0、fonttools 4.63.0。
- Poppler：`/opt/homebrew/bin/pdfinfo` 与 `pdftoppm`，26.11.0。
- 所有 runner 测试设置 `PYTHONDONTWRITEBYTECODE=1` 和案例独立 `MPLCONFIGDIR`，不向 v3 源目录写缓存。
- 完整回归机器可读汇总：`work/v5-regression/summary.json`。
- 包审计机器可读汇总：`work/v5-package-audit.json`。

初次使用默认 shim Python 时缺少 pandas，改用上述科学 Python；这不是 Skill 运行失败。另一次无 `pdfinfo`/`pdffonts` 的 PATH 复现出现预期 PDF QA 失败，随后用完整 Poppler PATH 重跑；最终记录均使用上述明确环境。

## 2. 冠军问题复现

执行 v3 原始 runner，输入为随包单图 `contract_case`，工作/输出均在独立 `work/v5-repro-v3-poppler/`：

```bash
PATH="/opt/homebrew/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 \
MPLCONFIGDIR="$PWD/work/v5-repro-v3-poppler/mpl" \
/Users/hy/miniforge3/bin/python3 outputs_v3/submission/scripts/run.py all \
  --input "$PWD/outputs_v3/submission/examples/contract_case" \
  --work "$PWD/work/v5-repro-v3-poppler/work" \
  --output "$PWD/work/v5-repro-v3-poppler/output"
```

实际结果：exit 0，`status=success`，QA 24/24；但 `output/` 没有 `visual_qa/`，`result.outputs` 没有 `visual_qa`。这复现了文档承诺与单图交付链不一致的问题。

## 3. 针对性修复测试

### 3.1 单图 PDF 真实渲染

相同输入改用 `outputs_v5/submission/scripts/run.py`，证据在 `work/v5-target-single/`：

- exit 0，`status=success`；QA **25/25**，required failures 0。
- 新增 `rendered_visual_qa_present` 通过。
- `visual_qa/visual_qa.json`：`status=rendered_pending_agent_review`，`method=pdftoppm-150dpi`，layout issues 空，warnings 空。
- `visual_qa/page-1.png` 存在且已真实查看。
- 单图 PDF 物理宽度 89 mm；PNG 1051×960 px，299.9994 dpi。

### 3.2 无 `pdftoppm` 降级

证据在 `work/v5-target-single-fallback/`。测试 PATH 只提供 `pdfinfo`、`pdffonts` 与系统工具，刻意不提供 `pdftoppm`：

- exit 0，`status=success`；QA **25/25**。
- page PNG 存在；JSON 明确记录 `method=png-copy-300dpi`，没有把它伪报为 PDF 栅格化。

### 3.3 单变量对照

对 v3/v5 上述同一单图案例：

- `work/plan.resolved.json`：字节一致。
- `work/figure_data.csv`：字节一致。
- SVG SHA-256 均为 `8fc9e7700bdf5280a18ef8bca4ede68f4e9a18ec29ed8e06cef9fb7bbbade529`。
- PNG SHA-256 均为 `a8288b200f912aeb1e1ceeb2f2f6c95889bfa65046b36f5ecbb73553862c6447`。
- PDF 均通过物理宽度、存在性和嵌入字体检查；PDF 文件哈希不同，未把含生成元数据的 PDF 二进制哈希一致作为判据。

## 4. v3 完整隔离回归

执行：

```bash
PYTHONDONTWRITEBYTECODE=1 /Users/hy/miniforge3/bin/python3 work/v5_run_regression.py
```

harness 对每个案例使用新的 `work/v5-regression/<case>/{work,output,mpl}`；显著性、损坏 plan、契约覆盖案例只复制原有 plan，输入保持只读。每个 runner 进程 PATH 前置 `/opt/homebrew/bin`，单个超时 120 秒。

| 案例 | exit / status | 图数 | QA 结果 | 判定 |
|-|-|-:|-|-|
| 中文长表 `synthetic-cn` | 0 / success | 2 | 37/37 | 通过 |
| Iris CSV `iris-real` | 0 / success | 2 | 36/36 | 通过 |
| Wine SQLite `wine-sqlite-real` | 0 / success | 2 | 37/37 | 通过；保留既有密集热图省略单元格数字警告 |
| 宽表时间序列 `wide-time` | 0 / success | 1 | 24/24 | 通过；单图 visual QA 存在 |
| Excel/JSON `formats-excel-json` | 0 / success | 1 | 24/24 | 通过；单图 visual QA 存在 |
| 契约语义 `contract-semantics` | 0 / success | 1 | 25/25 | 通过 |
| v3 双面板 `v3-design-dual-panel` | 0 / success | 2 | 37/37 | 通过 |
| 显著性 `significance` | 0 / success | 1 | 25/25 | 通过 |
| 损坏 plan `malformed-plan` | 0 / success | 1 | 24/24 | 自动 fallback；保留 JSONDecodeError 警告 |
| 无数据 `no-data` | 1 / partial | 0 | 15 项：11 pass、4 required fail | **符合预期**；不造图，不造 visual QA |
| 契约覆盖 `contract-override` | 0 / success | 1 | 25 项：24 pass、0 required fail、1 warning | 通过；保留既有 SD/SEM 冲突警告 |
| 随包最小示例 | 0 / success | 2 | 37/37 | 通过 |
| 随包契约示例 | 0 / success | 1 | 25/25 | 通过 |

汇总：**13/13 符合预期，failures=[]**。无数据的 4 个 required failures 是既有 `output_contract_fields_present`、`at_least_one_chart`、`captions_present`、`raw_snapshot_manifest`，用于阻止空结果被标记成功。

## 5. 真实视觉检查

通过图像读取工具实际打开以下最终 `visual_qa/page-1.png`，不是只检查文件存在：

1. `work/v5-target-single/output/visual_qa/page-1.png`：标题、SEM 误差、n=3、显著性括号和 p 值可见，无截断。
2. `work/v5-regression/synthetic-cn/output/visual_qa/page-1.png`：中文 A/B 面板、图例、轴和 n 标注可见，无遮挡。
3. `work/v5-regression/iris-real/output/visual_qa/page-1.png`：散点分组/回归线及箱线散点叠层可见，图例和离群点未裁切。
4. `work/v5-regression/wine-sqlite-real/output/visual_qa/page-1.png`：热图标签/colorbar 与柱图 n 标注可见；密集单元格数字按既有策略省略。
5. `work/v5-regression/v3-design-dual-panel/output/visual_qa/page-1.png`：A/B 面板、图例、误差和轴标签可见，无新增布局退化。

结论限于上述本地渲染；没有把 `rendered_pending_agent_review` 自动改写为所有隐藏案例视觉通过。

## 6. 差异范围与语法

对 v3/v5 `submission/` 做逐文件 SHA-256 集合比较（排除 v3 复制来的 `__pycache__`）：

- 运行代码无 only-v3 或 only-v5 文件；公开评审文档新增 `LICENSE`、`docs/REVIEW.md`、`docs/ARCHITECTURE.md` 和 `docs/example.svg`。
- 生产脚本仅 `README.md`、`scripts/charting.py`、`scripts/run.py`、`scripts/qa.py` 有差异。
- v4 的 `explicit["count"]` / count-frequency 自动规划代码不在 v5；v5 保留 v3 原有纯分类 count 支持。
- 6 个 Python 文件均通过 `ast.parse`，没有生成 `.pyc`。

## 7. 最终包审计

执行：

```bash
PYTHONDONTWRITEBYTECODE=1 /Users/hy/miniforge3/bin/python3 work/v5_audit_package.py
```

结果：status=pass；完整提交根目录 **32 个文件，169,564 bytes（约 0.162 MiB），最大单文件 51,457 bytes**。最终文件清单 SHA-256 为 `2a9fdbda28ff29857f9effb98532fd6059ec69dd8b2bc4c57f299adcc350351f`。全部通过严格 UTF-8 解码，无 NUL/二进制、符号链接、`__pycache__`/`.pyc` 或凭证模式命中。收尾阶段新增 `LICENSE`、`docs/REVIEW.md`、`docs/ARCHITECTURE.md` 与真实合成案例 `docs/example.svg`，仅用于公开评审，不改变运行代码；审计器原先的后缀白名单已按平台“UTF-8 文本”规则补充 LICENSE/SVG。`GITHUB_URL.txt` 第一行精确等于：

```text
https://github.com/SPYfighting/academic-skills-in-development/tree/research-data-visualization-v5.0.0/skills/research-data-visualization
```

## 8. 未执行事项与限制

- 未平台提交，未创建 attempt，未 dry-run，未打包 ARM，未执行 git 或推送。
- 指定 GitHub 分支公开可访问性未验证；不得沿用 v3 的 HTTP 200 结论。
- 未测试隐藏 Harbor 案例，不预测分数。
- PNG-copy 降级不是独立 PDF 渲染；已通过 `method` 区分。
- 若后续发现回归、视觉缺陷或审计失败，按假设卡执行 **not ready / 不再提交**，不追加功能。
