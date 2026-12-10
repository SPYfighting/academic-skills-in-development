# v3 实际验证记录

日期：2026-12-10。候选目录：`outputs/v3/submission/`。本记录只报告实际本地操作；**未平台提交、未执行任何 git 命令、未修改其他题目**。

## 1. 基线、规则与范围

- 已读取根 `AGENTS.md`、`resources/task.md`、`attempts.md`、v2 假设卡/验证记录及 v2 全部实现与测试。题目根目录实际不存在本题 `AGENTS.md`（读取返回 not found，glob 仅发现 `work/academic-skills-in-development/AGENTS.md`）；没有伪造或补建该文件。嵌套仓库规则也已读取，但本轮未修改该仓库副本。
- v1 attempt `152499`=69.3333；v2 attempt `152665`=**70.0**，当前冠军，差值 **+0.6667**。该幅度接近评估波动，不能证明预检门控有效。Harbor 摘要仍为通用文本，无分项，未据此推断评分细则。
- 基线包：`outputs/v2/submission/`；发布提交 `5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`；tag `statistical-inference-v2.0.0`。
- 实际环境：Python 3.12.14、NumPy 2.5.5、pandas 3.1.2、SciPy 1.18.1、statsmodels 0.15.0、Matplotlib 3.11.2、pytest 9.2.0。仅 work 虚拟环境的 xlrd 2.0.2 用于读取既有 Concrete `.xls`，不是 Skill 新依赖。
- 所有最终 Python 测试使用 `PYTHONDONTWRITEBYTECODE=1` 和 `python -B`。曾用 `py_compile` 做早期语法检查，生成的两个候选内 `__pycache__` 已在核对绝对路径后删除；最终包审计确认无缓存/二进制。

## 2. 唯一变量与代码差异

**唯一变量：逐分析、数值绑定的结构化解释卡及 QA。** 描述统计、completed、limited、failed 都生成 `interpretation_record`；卡片绑定父分析的 method/status/statistic/df/p、estimate/CI、effect/CI、additional_effect/CI，说明算术方向、单位/无量纲口径、p 分类和保守限制。卡片进入各分析 JSON、`result.json`、报告与 `analysis/interpretation_index.json`；`verify.py` 检查同源数值、方向、单位、p 分类、报告与索引。

相比 v2，最终包审计显示：

- 新增仅 2 个文件：`scripts/interpretation.py`、`tests/test_interpretation.py`。
- 核心既有文件变更仅 `scripts/analyze.py`（挂接卡片、索引、报告、失败分析卡片落盘）和 `scripts/verify.py`（解释绑定 QA）。
- 其余 9 个变更是对应文档/指定 URL：`README.md`、`SUBMISSION.md`、`SELFTEST.md`、`CHANGELOG.md`、`SKILL.md`、`docs/REVIEW.md`、`references/plan-schema.md`、`examples/minimal/EXPECTED.md`、`GITHUB_URL.txt`。
- 无删除；15 个文件逐字节不变，包括 `stats_methods.py`、`discover.py`、`preflight.py`、`tests/test_pipeline.py`、`tests/test_preflight.py`、`tests/run_scenarios.py`、`references/methods.md`、`requirements.txt` 和最小例科学输入。
- 未改检验选择、统计公式、CI、多重控制、任务方法优先、缺失/重复/异常处理、设计/单位/配对/端点/排除原则；未夹带门控放宽或通用格式支持变量。

机器差异与逐文件 SHA：`work/v3-package-audit.json`。

## 3. v2 全部单测与新增正负测试

实际最终命令：

```bash
work/.venv/bin/python -B -m pytest -q outputs/v3/submission/tests/test_pipeline.py
work/.venv/bin/python -B -m pytest -q outputs/v3/submission/tests/test_preflight.py
work/.venv/bin/python -B -m pytest -q outputs/v3/submission/tests/test_interpretation.py
```

结果：**9 passed in 0.90s**；**5 passed in 0.88s**；**7 passed in 51.70s**。日志分别为：

- `work/v3-final-unit-v2.log`
- `work/v3-final-preflight-tests.log`
- `work/v3-final-interpretation-tests.log`

新增 7 项测试实际覆盖：

1. 描述和推断卡存在；卡内 estimate/effect 与父分析一致；A−B、mm、dimensionless 明确；报告和索引一致。
2. 深拷贝比较证明卡片生成不改变 Welch 结果；limited 保持 statistic/p=null，并说明不可估计不等于无效应；chi-square 的 additional_effect 也精确绑定。
3. paired 方向为 after−before；实际失败分析仍有 failed 卡、报告条目和结构 QA。
4. 删除卡片：verify 退出 1，`compare.interpretation.exists` 失败。
5. 只篡改卡内 p：verify 退出 1，`compare.interpretation.p_value` 失败。
6. 把方向改为 B−A：verify 退出 1，`compare.interpretation.direction` 失败。
7. 只篡改索引 estimate：verify 退出 1，`interpretation_index_matches_result` 失败。

## 4. 7 类端到端场景

```bash
work/.venv/bin/python -B outputs/v3/submission/tests/run_scenarios.py \
  --root work/v3-final-scenarios
```

最终摘要：`work/v3-final-scenarios/summary.json`；日志：`work/v3-final-scenarios.log`。

| 场景 | 方法 | 总状态 / 分析状态 | discover/preflight/analyze/verify 退出码 | QA |
|---|---|---|---|---:|
| independent | Welch t | completed / completed | 0/0/0/0 | 41/41 |
| multi | classic ANOVA + Tukey | completed / completed | 0/0/0/0 | 37/37 |
| paired | paired t，宽表 | completed / completed | 0/0/0/0 | 38/38 |
| paired_long | paired t，长表 | completed / completed | 0/0/0/0 | 35/35 |
| categorical | Fisher exact | completed / completed | 0/0/0/0 | 35/35 |
| small_zero_variance | Welch 不可估计 | partial / limited | 0/0/2/0 | 35/35 |
| sqlite | 任务指定 Student t，只读 SQLite | completed / completed | 0/0/0/0 | 37/37 |

零方差仍为 `partial/limited`，statistic/p/effect 为 null；卡片没有包装成成功。SQLite 与任务显式方法优先回归通过。

## 5. 最小示例与独立回算

最终实际执行 discover → compile-only → gated preflight → analyze → verify，完整控制台日志：`work/v3-final-minimal.log`。

- discovery=ok；compile-only=compiled（1 条任务、5 个必填契约字段）；gate=passed。
- analyze=completed，`contract_gaps=[]`；verify=**passed，66 checks，0 failures**。
- 描述与比较均有卡片；`analysis/interpretation_index.json`、报告和父分析一致。

`work/v3-minimal-independent-check.py` 不导入 `stats_methods.py`，从清洗 CSV 独立使用 NumPy/SciPy 回算并检查卡片绑定。结果 **14 checks，0 failures**，见 `work/v3-minimal-independent-summary.json`、`work/v3-final-minimal-independent.log`：

- nA=nB=4；A−B = −2 mm；
- Welch t = −2.1908902300206647；df = 6；
- 双侧 p = 0.07098765432098761；
- 95% CI = [−4.233714695164714, 0.23371469516471377]；
- Hedges g = −1.3471246421591014。

## 6. v2/v3 同输入逐字段数值一致性

`work/v3-numeric-consistency.py` 对 7 个场景、最小例和 3 个 UCI 数据集做精确 JSON 比较：

- 场景与 UCI：v2 实际重新运行在与 v3 **完全相同的输入目录**；SQLite 也使用同一数据库文件。
- 最小例：v2/v3 的 data/case/task/plan SHA-256 分别相同。
- 对每个分析，比较 v2 的**所有既有字段**，不是只比较 p 值；另比较 sources 的哈希/行数/query、quality、changes、总状态和契约缺口。
- 每个分析只允许新增 `interpretation_record`；卡内 statistic/df/p/estimate/effect/additional_effect 必须与父分析完全一致。

最终结果：**passed，482 comparisons，15 analyses，0 failures**。报告：`work/v3-numeric-consistency.json`；日志：`work/v3-final-numeric-consistency.log`。

验证过程中曾有一次比较失败：重新生成 v3 SQLite 场景后，数据库文件 SHA 与早先单独生成的 v2 数据库不同，统计字段仍一致。没有忽略该失败或放宽哈希比较；随后让 v2 在与 v3 完全相同的 SQLite/场景输入上重跑，最终 482 项全部通过。早期 UCI 独立脚本还因输出目录连字符/下划线不匹配出现 FileNotFoundError；仅修正 work 验证脚本路径后重跑通过，候选科学代码未因此改变。

## 7. 本机 UCI 快照独立数值回算（本地非官方验证）

来源严格限于旧题只读缓存 `题目/2026-12学术效率-数据分析-科研多步骤数据分析Skill/work/research/uci`；未修改该题。准备脚本 `work/v3-uci-prepare.py` 只在本题 work 写入自写任务/计划/转换表。三者都标注 `LOCAL UCI validation only; not a platform official case or answer`。

来源证据：`work/v3-uci/inputs/provenance.json`。

- Concrete：1030×9，SHA-256 `710076c66b9ca3f8050e7942f3dcbdbe04013534daeb0077ffd3079a52d8e0c4`。
- Iris：150×5，SHA-256 `6f608b71a7317216319b4d27b4d9bc84e6abd734eda7872b71a458569e2656c0`。
- Wine：178×14，SHA-256 `6be6b1203f3d51df0b553a70e57b8a723cd405683958204f96d23d7cd6aea659`。

v2/v3 都对同一 `work/v3-uci/inputs/` 运行 discover → gate → analyze → verify。v3 最终日志：`work/v3-final-uci-v3-rerun.log`。

| 本地数据 | 自写任务明确指定的方法 | preflight | 总状态 | contract_gaps | QA |
|---|---|---|---|---|---:|
| Concrete | 9 变量描述；AgeDays–MPa Pearson r/CI | passed | completed | [] | 60/60 |
| Iris | 三个明确独立 species 的 ANOVA + Tukey | passed | completed | [] | 62/62 |
| Wine | 三个明确独立 cultivar 的 Kruskal + Holm；unit=null | passed | partial（单位待确认） | [] | 60/60 |

`work/v3-uci-independent-check.py` 不导入统计内核，直接从清洗 CSV 用 SciPy/statsmodels 回算 Pearson r/p/Fisher-z CI、ANOVA F/p、三个 Tukey adjusted p、Kruskal H/p、三个 Mann–Whitney raw/Holm p，并检查行数、契约、QA、Wine null 单位与人工确认。最终结果：**36 checks，0 failures**，见 `work/v3-uci/v3-runs/independent-summary.json`、`work/v3-final-uci-independent.log`。

Concrete 转换实际出现 pandas `Pandas4Warning`（xlrd 引擎弃用），转换成功，未伪报无警告。Wine 的 partial 是预期诚实降级。**所有 UCI 数字均为本地非官方验证，不是平台固定案例、白板、正式答案或新得分，未把数据/计划放进提交包。**

## 8. 严格包审计

最终命令：

```bash
work/.venv/bin/python -B work/v3-package-audit.py
ruby -ryaml -e '<Psych frontmatter assertions>' outputs/v3/submission/SKILL.md
```

结果日志：`work/v3-final-package-audit.log`、`work/v3-final-yaml-audit.log`；机器报告：`work/v3-package-audit.json`。

- **28 个文件**（≤50）；**总计 210651 bytes**（≤2MB）；最大 `scripts/analyze.py` **41506 bytes**（≤500KB）。
- 全部严格 UTF-8 文本；Python AST、JSON 解析通过；Ruby/Psych 实际解析 YAML frontmatter 通过，name=`design-aware-statistical-analysis`，description 非空（532 字符）。
- **0 符号链接、0 二进制/NUL、0 凭证匹配、0 个人绝对路径、0 缓存目录**。
- 无 `result.json`/QA/log/预检运行时产物，无 UCI 数据快照或白板文件；唯一 CSV 是明确标注的合成最小例。
- `SUBMISSION.md` 含好任务/好作品/好效果。
- `GITHUB_URL.txt` 第一行严格为：
  `https://github.com/SPYfighting/academic-skills-in-development/tree/statistical-inference-v3.0.0/skills/design-aware-statistical-analysis`

## 9. 限制、未做事项与回滚条件

- 未运行平台固定案例，未平台提交，未执行 dry-run，未产生 v3 attempt、bundle 或分数；本地测试不能证明相对基础 Agent 的增益或未来得分。
- 因禁止 git 操作，未推送 v3 tag/目录，未做匿名 HTTP 200 验证；填写指定 URL 不代表远端已发布。
- 解释卡证明数值来源与算术文字一致，不能证明研究设计、单位、端点意义、实际意义或因果正确；模板解释不替代领域审查。
- paired-long 的内建独立数值回算仍只覆盖 paired-wide；但 paired-long 的所有 v2 字段已包含在 482 项精确一致性比较中。稀疏 RxC、混合模型、生存、权重、多重插补仍超出范围。
- v2 的 +0.6667 接近评估波动，不能声称预检门控已证实有效；v3 也不以本地完备性自述替代平台效果证据。

出现以下任一情况，回滚到 `outputs/v2/submission/` / `statistical-inference-v2.0.0`：任一既有统计字段变化；继承测试、7 类场景、最小例或 UCI 独立回算回归；解释卡缺卡/改数/方向篡改未被 QA 检出；limited/failed 被包装成成功；为解释而猜设计/单位/配对/端点/排除/方法；包审计失败；或平台实测回退且无法区分波动与实现回归。
