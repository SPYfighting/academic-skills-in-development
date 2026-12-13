# v2 验证记录：真实数据到图稿端到端链

日期：2026-12-13（Asia/Shanghai）。对象：`outputs/v2/submission`（从 v1 完整复制后只补数据推导链）。性质：本地合成代表性与回归验证；**未运行官方隐藏案例、未 Git、未 dry-run、未提交，无新官方分数，配额仍 1/5**。

## 1. 0 分基线与具体修复

官方事实：attempt `156831` 为最终 0/100，摘要 “The grader did not find a complete, genuinely-derived solution”。官方没有提供更细分项扣分，以下缺口来自本地代码核查：

- v1 示例直接硬编码点列，无原始数据文件、派生统计或误差线。
- v1 只导出目标文件，没有从同一 Figure 产出可编辑 SVG。
- v1 result 只有文件名，没有输入/产物字节数、SHA-256 和来源链。
- v1 10 项测试没有独立复算统计或核对点映射。

v2 修复证据：`examples/raw_data.csv` 为实际读取的 24 行 CSV；`plotting_example.py` 计算 8 组均值、样本 SD 与 SEM；`export_artwork.py` 保存原始数据快照、派生统计及同一 Figure 的 SVG/目标导出；`scripts/lineage.py` 和 `build_result.py` 写实际哈希与动态结果。v1 格式探针、动态字段和包审计继续执行，新增 smoke 不是主要修复。

## 2. 实际运行命令

```text
wsl -d Ubuntu-24.04 -- python3 /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研绘图-规范导出与文件检查/work/run_selftest_v2.py
wsl -d Ubuntu-24.04 -- python3 .../outputs/v2/submission/scripts/preflight.py --package .../outputs/v2/submission --smoke --report .../work/preflight-v2.json
wsl -d Ubuntu-24.04 -- bash -lc 'playground --version && playground trace validate --trace .../work/traces/v2.jsonl'
```

环境：WSL Ubuntu 24.04，项目 scoped venv；Matplotlib 3.11.2、Pillow 13.0.0、PyMuPDF 2.2、pdfplumber 0.11.11、fontTools 4.69.1；Playground CLI 0.1.61。未安装/调用 Ghostscript，EPS 正例不要求渲染；缺失渲染器反例仍诚实失败。

## 3. 真实生成产物

提交包 `outputs/v2/submission/` 保持纯文本，不含运行结果。真实结果位于包外：

| 案例 | 目标产物与可编辑源 | result/preflight |
|---|---|---|
| TIFF | `outputs/v2/validation/tiff/example.tiff`、`example.source.svg` | 两者均 `success/all_pass=true`；另有 `source_data.csv`、`derived_statistics.csv`、`example_preview.png`、`run_manifest.json` |
| PDF | `outputs/v2/validation/pdf/example.pdf`、`example.source.svg` | `success/all_pass=true`；PyMuPDF 实际渲染 `example_preview.png` |
| EPS | `outputs/v2/validation/eps/example.eps`、`example.source.svg` | `success/all_pass=true`；结构检查通过，未声称 Ghostscript 渲染 |

主 TIFF 的独立报告：`outputs/v2/validation/tiff/independent-verification.json`。result 的 7 个 artifact 均引用当前真实文件、字节数和 SHA-256，3 个输入也重新核对一致；`result.json` 为避免递归自哈希而不散列自身。

### 核心文件身份

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| 原始输入/快照 `raw_data.csv` / `source_data.csv` | 447 | `c15b962851e8f4cf4c09abdfb4ac0ef8d051ff37efa01e3b02afa0bb55ff0bec` |
| `derived_statistics.csv` | 490 | `bbffec93df7591779a328f3ec25d6def8c1480edfa2ab8a08ee1e77d6278d02c` |
| TIFF `example.tiff` | 142110 | `121a7d702eaeba8b1c5c09b9651f7cb8a3f610de55da60acaccb1927a63dee90` |
| TIFF 案例 SVG `example.source.svg` | 25094 | `6c7e81fc1d38064fac8b2edeae6e58a5b773590dda06ca347b42d8ddae8c34fc` |
| PDF `example.pdf` | 15920 | `2f7ee98a9ec1001ba92d0302fd0baa82779fe8ba6345a67b23461b6a4d74c920` |
| EPS `example.eps` | 59609 | `be3d4ceb9800dded295c273d7e84ed279d6c719339ab67ad3ff47c36eb8f822f` |

## 4. 独立数值与图元复算

`work/independent_verify_v2.py` 不使用包内统计/lineage helper，直接从 CSV 以 `sum/n`、`sqrt(sum((x-mean)^2)/(n-1))`、`SD/sqrt(n)` 复算，并重新调用案例 Figure 检查实际坐标。结果 **25/25 通过**：

- 24 行、8 组、每组 3 重复；24 个原始点和 8 个均值点全部匹配。
- 8 段垂直误差线端点全部等于 `mean ± SEM`。
- 均值、样本 SD、SEM、误差线端点的最大绝对误差均 **0.0**（相对导出 CSV 的十进制值）。

| 条件 | 时间 h | 均值 | 样本 SD | SEM |
|---|---:|---:|---:|---:|
| Control | 0 | 1.0 | 0.2 | 0.11547005383792514 |
| Control | 1 | 1.5 | 0.2 | 0.11547005383792514 |
| Control | 2 | 2.0 | 0.20000000000000007 | 0.1154700538379252 |
| Control | 3 | 2.4 | 0.2 | 0.11547005383792514 |
| Treatment | 0 | 1.1 | 0.2 | 0.11547005383792516 |
| Treatment | 1 | 2.0 | 0.3999999999999999 | 0.23094010767585027 |
| Treatment | 2 | 2.6 | 0.3999999999999999 | 0.23094010767585027 |
| Treatment | 3 | 3.1 | 0.3999999999999999 | 0.23094010767585027 |

变更敏感性反证：把 Treatment/3h/replicate 1 从 3.1 改为 4.1 后，实际派生均值变为 **3.4333333333333336**，原始快照哈希与 SVG 字节均改变；没有沿用无关预生成图。

## 5. 可编辑性、格式与画面

- SVG：XML 可解析，主案例实测 **17 个 text、36 个 path、0 个嵌入 image**；标题文本保留，`svg.fonttype=none`。这证明文本/矢量结构可编辑，**未声称 Inkscape/Illustrator 外部编辑器兼容测试**。
- TIFF：独立 Pillow 读取 **1920×1080 px、300×300 DPI、RGB、Compression tag 5=LZW**；物理尺寸复算 **6.4×3.6 in**。
- PDF：MediaBox 6.4×3.6 in，RGB、内嵌字体、透明度和 1.5 pt 要求项通过，PyMuPDF 实际渲染。
- EPS：EPS header、BoundingBox、RGB 和内嵌字体实测通过；无原生 alpha 按题面边界处理。
- 已实际打开 TIFF 1920×1080 预览和 PDF 922×519 预览：四个图例项、原始点、均值线、误差线、标题和坐标轴完整，未见明显边缘裁切、缺字或排版错乱。EPS 未做视觉渲染，不扩张结论。

## 6. 回归、共享 preflight 与 trace

- `work/run_selftest_v2.py`：**12/12 通过，0 failed**。包括 TIFF/PDF/EPS 正例、RGBA、文件超限、缺 make_figure、EPS 渲染器缺失、动态字段、包审计、二进制拒收、输入变更传播和共享 smoke。
- 最终 `work/preflight-v2.json`：`ok=true`，**18 个 UTF-8 文本文件、77577 bytes、0 error**；smoke **5/5**。直接入口已禁用字节码写入，包内无 `__pycache__`。
- 当前 `work/traces/v2.jsonl`：Playground CLI 0.1.61 报告 **62 jsonl_events / 62 usable_events / valid=true**。
- `GITHUB_URL.txt` 已从 v1.0.0 递增为 **`scientific-figure-export-preflight-v1.1.0`**；这是计划 tag，本轮未 Git 发布、未声称匿名 tag 可访问。

## 7. 边界与结论

本地证据完成“真实输入→统计与 Figure→可编辑源→目标导出→真实哈希结果”的闭环，并保留 v1 有效格式检查。示例数值明确是合成代表性实现数据，不是实验结果或官方数据；正式隐藏案例仍必须运行其实际 `make_figure()`，无独立 `data_file` 时不得虚构 raw-data 输入。未进行多轮审核、dry-run 或正式提交，不预测官方提分。
