# v4 实际验证记录

日期：2026-12-10。候选目录：`outputs/v4/submission/`。本记录只报告实际本地操作；**未平台提交、未 dry-run、未执行任何 git 命令、未修改其他题目**。

## 1. 基线、规则与范围

- 已读取根 `AGENTS.md`、`resources/task.md`、`attempts.md`、v2/v3 假设卡与验证记录，以及 v2 的统计执行、发现、预检、QA 和测试实现。题目根目录不存在专属 `AGENTS.md`，读取返回 not found，未伪造或补建。
- v1 attempt `152499`=69.3333；v2 attempt `152665`=**70.0**，当前冠军；v3 attempt `153159`=**69.6667**，相对 v2 **−0.3333**。解释卡变量记为未转化增益；Harbor 摘要无分项，不将回退武断归因为假设错误、实现回归或评估波动中的某一个。
- v4 由 `outputs/v2/submission/` 复制，源/目标初次均为 26 个文件；未继承 v3 的 `scripts/interpretation.py`、解释卡测试或 QA。v3 目录与记录保留归档。
- 代码审计确认具体缺口：v2 `verify_paired()` 对非 `paired_wide` 直接返回，paired-long 只有结构/产物 QA；paired-wide 有 statistic/p/mean 数值回算。v2/v3 验证记录亦明确列出该限制。因此唯一变量定为 paired-long 独立数值复核/QA。
- 配额仍按 **3/5**，本地制备不占次数，保留最后 1 次。实际环境：Python 3.12.14、NumPy 2.5.5、pandas 3.1.2、SciPy 1.18.1、statsmodels 0.15.0、Matplotlib 3.11.2、pytest 9.2.0。所有 Python 测试均使用 `PYTHONDONTWRITEBYTECODE=1` 和 `python -B`。

## 2. 唯一变量与代码差异

**唯一变量：仅为 completed paired-long paired-t 加入独立数值复核与 QA。**

`verify.py` 新增 `verify_paired_long()`：从 cleaned 长表独立重建 subject-condition 配对，检查重复映射及条件存在性，按 after−before 形成差值，复算 n、t、df、双侧 p、均值差及其 CI 两端、Cohen dz 点估计，并核对 `post minus pre` 方向。数值容差沿用既有 `close()` 的 `1e-9`。新增 `tests/test_paired_long_qa.py`，没有改动统计执行代码。

最终包审计确认：

- 新增仅 `tests/test_paired_long_qa.py`；无删除。
- 唯一变更的可执行文件是 `scripts/verify.py`；其余变更为 `README.md`、`SKILL.md`、`SELFTEST.md`、`CHANGELOG.md`、`SUBMISSION.md`、`docs/REVIEW.md`、`GITHUB_URL.txt`。
- 18 个既有文件逐字节不变，包括 `scripts/analyze.py`、`scripts/stats_methods.py`、`scripts/discover.py`、`scripts/preflight.py`、`tests/test_pipeline.py`、`tests/test_preflight.py`、`tests/run_scenarios.py`、`references/methods.md`、最小例科学输入等。
- 未改检验选择、统计公式、CI、多重控制、预检门控、任务指定方法优先、设计/单位/配对/端点/排除原则或解释文本。

机器差异与逐文件 SHA：`work/v4-package-audit.json`。

## 3. v2 的 9+5 单测与新增 5 项正负测试

实际最终命令：

```bash
work/.venv/bin/python -B -m pytest -q outputs/v4/submission/tests/test_pipeline.py
work/.venv/bin/python -B -m pytest -q outputs/v4/submission/tests/test_preflight.py
work/.venv/bin/python -B -m pytest -q outputs/v4/submission/tests/test_paired_long_qa.py
```

结果：**9 passed in 1.65s**；**5 passed in 0.84s**；**5 passed in 8.19s**。日志：

- `work/v4-final-unit-v2.log`
- `work/v4-final-preflight-tests.log`
- `work/v4-final-paired-long-tests.log`

新增 5 项测试实际覆盖：

1. **正向**：完整执行 discover → gated preflight → analyze → verify；独立根据六对差值复算全部 9 个新增 QA 项，全部通过。
2. **统计量篡改**：将真实 `result.json` 的 statistic 加 0.5，verify 退出 1，`paired_long.statistic` 失败。
3. **p 篡改**：将真实 p 改为 0.123456789，verify 退出 1，`paired_long.p_value` 失败。
4. **CI 篡改**：将真实 CI 下限加 0.25，verify 退出 1，`paired_long.ci_low` 失败。
5. **方向篡改**：将真实方向改为 `pre minus post`，verify 退出 1，`paired_long.direction` 失败。

负向测试均先确认 JSON 内容实际发生变化，再重跑 verify；不是只对 mock 函数或预期异常作断言。

paired-long 正向数值为：差值 `[1,1,0,1,2,2]` s，n=6，均值=1.1666666666666667 s，SD=0.752772652709081 s，t=3.796283011826483，df=5，双侧 p=0.01267660247801449，95% CI=[0.3766802161747147, 1.9566531171586188]，Cohen dz=1.5498260496951668。详见 `work/v4-final-scenarios/paired_long/output/analysis/primary.json` 与 `qa.json`。

## 4. v2 的 7 类端到端场景

```bash
work/.venv/bin/python -B outputs/v4/submission/tests/run_scenarios.py \
  --root work/v4-final-scenarios
```

最终摘要：`work/v4-final-scenarios/summary.json`；日志：`work/v4-final-scenarios.log`。另让 v2 在完全相同的 `work/v4-final-scenarios/*/input/` 重跑，日志：`work/v4-final-v2-on-v4-scenarios.log`。

| 场景 | 方法 | 总状态 / 分析状态 | v4 discover/preflight/analyze/verify 退出码 | v2 QA → v4 QA |
|---|---|---|---|---:|
| independent | Welch t | completed / completed | 0/0/0/0 | 16 → 16 |
| multi | classic ANOVA + Tukey | completed / completed | 0/0/0/0 | 12 → 12 |
| paired | paired t，宽表 | completed / completed | 0/0/0/0 | 13 → 13 |
| paired_long | paired t，长表 | completed / completed | 0/0/0/0 | **10 → 19** |
| categorical | Fisher exact | completed / completed | 0/0/0/0 | 10 → 10 |
| small_zero_variance | Welch 不可估计 | partial / limited | 0/0/2/0 | 10 → 10 |
| sqlite | 任务指定 Student t，只读 SQLite | completed / completed | 0/0/0/0 | 12 → 12 |

零方差仍为 `partial/limited`，statistic/p/effect 为 null；SQLite 与任务显式方法优先回归通过。v2 在相同输入上的 analyze 退出码也全部符合预期，verify 全部通过。

最小例另对 v2/v4 使用同一 `outputs/v4/submission/examples/minimal/` 运行；两者均 completed、`contract_gaps=[]`、18 项 QA 全通过。日志：`work/v4-final-minimal.log`。

## 5. v2/v4 同输入全部既有分析字段精确一致性

`work/v4-numeric-consistency.py` 对 7 个场景、最小例和 3 个 UCI 数据集做精确 JSON/字节比较：

- 每对版本使用**同一个输入目录**；SQLite 也使用同一数据库文件。报告保留所有输入文件 SHA-256 manifest。
- 比较每个 v2 分析的所有顶层字段及其全部嵌套数值，另比较 whole-analysis JSON、字段集合、逐分析落盘 JSON 与 result 内分析的一致性；不允许新增或删除字段。
- 另比较 sources 的哈希/行数/query、quality、changes、status、planning、figures、errors/warnings、pending_human，以及 `report.md`（含解释文本）的精确字节。
- 最小例的 data/case/task/plan 也分别验证与 v2 复制源逐字节一致。

最终结果：**passed，508 comparisons，15 analyses，0 failures**。报告：`work/v4-numeric-consistency.json`；日志：`work/v4-final-numeric-consistency.log`。因此目标“无统计数值变化”达成，报告/解释文本也未变化。

## 6. 本机 UCI 快照独立数值回算（本地非官方验证）

既有 `work/v3-uci/inputs/` 仅作为本题已准备的本地非官方验证输入，16 个输入/provenance 文件被逐文件 SHA 相同地复制到 `work/v4-uci/inputs/`；未继承任何 v3 代码。输入内 `case_id=local-uci-*-v3` 是保留的历史标识，不表示使用 v3 实现。原始快照仍只读来源于旧题研究缓存，未修改其他题目：

- Concrete：1030×9，SHA-256 `710076c66b9ca3f8050e7942f3dcbdbe04013534daeb0077ffd3079a52d8e0c4`。
- Iris：150×5，SHA-256 `6f608b71a7317216319b4d27b4d9bc84e6abd734eda7872b71a458569e2656c0`。
- Wine：178×14，SHA-256 `6be6b1203f3d51df0b553a70e57b8a723cd405683958204f96d23d7cd6aea659`。

v2/v4 均对同一 `work/v4-uci/inputs/` 运行 discover → gate → analyze → verify。日志：`work/v4-final-uci-runs.log`。

| 本地数据 | 自写任务明确指定的方法 | preflight | v4 总状态 | contract_gaps | v4 QA |
|---|---|---|---|---|---:|
| Concrete | 9 变量描述；AgeDays–MPa Pearson r/CI | passed | completed | [] | 12/12 |
| Iris | 三个明确独立 species 的 ANOVA + Tukey | passed | completed | [] | 14/14 |
| Wine | 三个明确独立 cultivar 的 Kruskal + Holm；unit=null | passed | partial（单位待确认） | [] | 12/12 |

`work/v4-uci-independent-check.py` 不导入统计内核，直接从清洗 CSV 用 SciPy/statsmodels 回算 Pearson r/p/Fisher-z CI、ANOVA F/p、三个 Tukey adjusted p、Kruskal H/p、三个 Mann–Whitney raw/Holm p，并检查行数、契约、QA、Wine null 单位与人工确认。最终结果：**36 checks，0 failures**，见 `work/v4-uci/v4-runs/independent-summary.json`、`work/v4-final-uci-independent.log`。

**所有 UCI 数字均为本地非官方验证，不是平台固定案例、白板、正式答案或新得分，未把数据/计划放进提交包。**

## 7. 严格包审计

最终命令：

```bash
work/.venv/bin/python -B work/v4-package-audit.py
ruby -ryaml -rjson -e '<Psych frontmatter assertions>' outputs/v4/submission/SKILL.md
```

结果日志：`work/v4-final-package-audit.log`、`work/v4-final-yaml-audit.log`；机器报告：`work/v4-package-audit.json`。

- **27 个文件**（≤50）；**总计 188937 bytes**（≤2MB）；最大 `scripts/analyze.py` **40261 bytes**（≤500KB）。
- 全部严格 UTF-8 文本；Python AST、JSON 解析通过；Ruby/Psych 实际解析 YAML frontmatter 通过，name=`design-aware-statistical-analysis`，description 非空（504 字符）。
- **0 符号链接、0 二进制/NUL、0 缓存、0 凭证匹配、0 个人绝对路径**。
- 无 `result.json`/QA/log/预检运行时产物，无 UCI 数据快照或白板文件；唯一 CSV 是明确标注的合成最小例；无 v3 解释卡文件。
- `SUBMISSION.md` 含好任务/好作品/好效果。
- `GITHUB_URL.txt` 第一行严格为：
  `https://github.com/SPYfighting/academic-skills-in-development/tree/statistical-inference-v4.0.0/skills/design-aware-statistical-analysis`

## 8. 限制、未做事项与回滚条件

- 未运行平台固定案例，未平台提交，未 dry-run，未产生 v4 attempt、bundle 或分数；本地测试不能证明相对基础 Agent 的增益或未来得分。
- 因禁止 git 操作，未推送 v4 tag/目录，未做匿名 HTTP 200 验证；填写指定 URL 不代表远端已经可访问。
- 新 QA 证明结果与 cleaned 长表及显式映射一致，不能证明研究设计、单位、条件标签、实际意义或因果解释正确。
- 新数值回算仅覆盖 completed paired-long paired-t；包括原始估计 CI，不包括 Cohen dz 的非中心 t CI 独立反演。paired-long Wilcoxon、paired-wide CI、其他模型全字段回算未在本轮扩展，保持单变量。
- 稀疏 RxC、混合模型、生存、权重、多重插补仍超出范围。

出现以下任一情况，回滚到 `outputs/v2/submission/` / `statistical-inference-v2.0.0`：任一既有分析字段/统计数值或解释文本变化；9+5 继承测试、7 类场景、最小例或 UCI 独立回算回归；paired-long 正确结果误报或 statistic/p/CI/方向篡改漏检；新 QA 改变统计执行、预检门控或设计/单位/配对原则；包审计失败；或未来平台实测 v4 相对 v2 回退且无法区分波动与实现回归。最后 1 次仅保留用于稳定性收尾。
