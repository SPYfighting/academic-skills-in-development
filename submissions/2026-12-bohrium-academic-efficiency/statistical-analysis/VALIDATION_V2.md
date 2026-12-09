# v2 实际验证记录

日期：2026-12-09。候选目录：`outputs/v2/submission/`。本记录只报告实际本地运行；未平台提交、未执行 git 操作、没有 v2 attempt 或平台分数。

## 1. 环境与范围

实际环境：Python 3.12.14、NumPy 2.5.5、pandas 3.1.2、SciPy 1.18.1、statsmodels 0.15.0、Matplotlib 3.11.2、pytest 9.2.0。为读取既有 Concrete `.xls`，仅在本题 `work/.venv` 额外安装 xlrd 2.0.2；它不是 Skill 运行依赖，未写入 `requirements.txt`。

所有最终命令均在本题目录以 `set -euo pipefail`、`PYTHONDONTWRITEBYTECODE=1` 和 `python -B` 运行。v1 原目录 `outputs/submission/` 未覆盖；其他题目只读复用 UCI 快照，未修改。

## 2. v1 的 9 项单测与新增 5 项正负测试

```bash
work/.venv/bin/python -B -m pytest -q outputs/v2/submission/tests/test_pipeline.py
work/.venv/bin/python -B -m pytest -q outputs/v2/submission/tests/test_preflight.py
```

实际结果：**9 passed in 1.00s**；**5 passed in 1.09s**。日志：`work/v2-final-unit-v1.log`、`work/v2-final-preflight-tests.log`。

新增测试实际覆盖：

1. 正向：compile-only 原样编译最小例 `REQ-L003` 与 5 个契约叶子，完整计划 preflight=passed，1/1 要求绑定。
2. 负向：删除任务绑定后退出 2，`requirement_bound:REQ-L003` 失败。
3. 负向：增加未映射的 `custom_required_number` 后退出 2，对应 required-contract 检查失败。
4. 负向：通过预检后修改计划，`analyze.py` 退出 2；保存 `partial`、`errors[0].stage=preflight`、`analyses={}`，错误含 `Stale preflight`。
5. 安全正向：只有“Compare the measurements...”时，模板 `analyses=[]`，单位保持 null，编译结果没有 design/pairing/method/units 推断。

旧测试 `test_pipeline.py` 逐字未改；`stats_methods.py` 逐字节未改。

## 3. v1 的 7 类端到端场景

```bash
work/.venv/bin/python -B outputs/v2/submission/tests/run_scenarios.py \
  --root work/v2-final-scenarios
```

每个场景实际执行 discover → gated preflight → analyze → verify。结果摘要：`work/v2-final-scenarios/summary.json`；控制台日志：`work/v2-final-scenarios.log`。

| 场景 | 方法 | 总状态 / 分析状态 | 退出码（discover/preflight/analyze/verify） | QA |
|---|---|---|---|---:|
| independent | Welch t | completed / completed | 0/0/0/0 | 16/16 |
| multi | classic ANOVA + Tukey | completed / completed | 0/0/0/0 | 12/12 |
| paired | paired t，宽表 | completed / completed | 0/0/0/0 | 13/13 |
| paired_long | paired t，长表映射 | completed / completed | 0/0/0/0 | 10/10 |
| categorical | Fisher exact | completed / completed | 0/0/0/0 | 10/10 |
| small_zero_variance | Welch 不可估计 | partial / limited | 0/0/2/0 | 10/10 |
| sqlite | 任务指定 Student t，只读 SQLite | completed / completed | 0/0/0/0 | 12/12 |

零方差场景保持 `statistic=null`、`p_value=null`、标准化效应 null 和人工单位提示，没有把退出码 2 隐藏成成功。SQLite 与显式方法优先级回归通过。

## 4. 最小示例与独立数值/契约 QA

实际流程：

```bash
work/.venv/bin/python -B outputs/v2/submission/scripts/discover.py \
  --input outputs/v2/submission/examples/minimal --work work/v2-final-minimal-work
work/.venv/bin/python -B outputs/v2/submission/scripts/preflight.py \
  --input outputs/v2/submission/examples/minimal --work work/v2-final-minimal-work
work/.venv/bin/python -B outputs/v2/submission/scripts/preflight.py \
  --input outputs/v2/submission/examples/minimal --work work/v2-final-minimal-work \
  --plan outputs/v2/submission/examples/minimal/analysis_plan.json
work/.venv/bin/python -B outputs/v2/submission/scripts/analyze.py \
  --input outputs/v2/submission/examples/minimal --work work/v2-final-minimal-work \
  --output work/v2-final-minimal-output \
  --plan outputs/v2/submission/examples/minimal/analysis_plan.json
work/.venv/bin/python -B outputs/v2/submission/scripts/verify.py \
  --output work/v2-final-minimal-output \
  --plan outputs/v2/submission/examples/minimal/analysis_plan.json
```

实际输出：discovery=ok；compile-only=compiled（1 条任务、5 个必填契约字段）；gated preflight=passed；analysis=completed、`contract_gaps=[]`；verify=**passed，18 checks，0 failures**。`result.json` 的 `planning.preflight_status=passed`、绑定数/任务数=1/1，并导出 `plan_review.md` 与 `analysis/task_contract.json`。

独立 QA 从清洗 CSV 复算，与 `analysis/compare.json` 一致：

- A−B = −2 mm；Welch t = −2.1908902300206647；df = 6；
- 双侧 p = 0.07098765432098761；
- 95% CI = [−4.233714695164714, 0.23371469516471377]；
- Hedges g = −1.3471246421591014，近似非中心 t 95% CI [−2.72499294952353, 0.10835513871183643]。

Matplotlib 仅在可写 work 目录构建字体缓存，不影响数值。

## 5. 真实 UCI 快照：本地非官方计划/执行验证

来源严格限于用户指定的旧题只读缓存：`题目/2026-12学术效率-数据分析-科研多步骤数据分析Skill/work/research/uci`。原文件未改，来源 SHA 与行数存于 `work/v2-uci/provenance.json`：

- Concrete `Concrete_Data.xls`：SHA-256 `710076c66b9ca3f8050e7942f3dcbdbe04013534daeb0077ffd3079a52d8e0c4`，1030×9；
- Iris `iris.data`：SHA-256 `6f608b71a7317216319b4d27b4d9bc84e6abd734eda7872b71a458569e2656c0`，150×5；
- Wine `wine.data`：SHA-256 `6be6b1203f3d51df0b553a70e57b8a723cd405683958204f96d23d7cd6aea659`，178×14。

`work/v2-uci-prepare.py` 仅在本题 work 中转换/写入验证输入和自写任务。三者都明确标注 `LOCAL UCI validation only; not a platform official case or answer`。本地任务明确指定方法，未根据数据集名称猜设计或配对。每个数据集实际运行 discover → compile-only → gate → analyze → verify；Concrete/Iris 的 analyze 预期退出 0，Wine 因来源没有单位预期退出 2，所有 verify 必须退出 0。

| 本地数据 | 明确任务与计划 | preflight | 总状态 | contract_gaps | QA |
|---|---|---|---|---|---:|
| Concrete | 9 变量描述；AgeDays 与 MPa 强度的 Pearson r/CI | passed | completed | [] | 12/12 |
| Iris | 三种明确独立 species 的 ANOVA + Tukey | passed | completed | [] | 14/14 |
| Wine | 三种明确独立 cultivar 的 Kruskal + Holm；单位 null | passed | partial（单位待确认） | [] | 12/12 |

独立回算脚本 `work/v2-uci-independent-check.py` 不导入 `stats_methods.py`，直接从清洗 CSV 使用 SciPy/statsmodels 重算：

- Concrete Pearson r、p、Fisher-z CI；
- Iris ANOVA F/p 及三个 Tukey adjusted p；
- Wine Kruskal H/p、三个 Mann–Whitney raw p 与 Holm adjusted p；
- 行数、QA/preflight/契约、Wine `unit=null` 与 pending human。

实际结果：**36 checks，0 failures**，见 `work/v2-uci/independent-summary.json`、`work/v2-final-uci-independent.log`。Wine 的总体 partial 是预期的诚实降级，不是运行失败。xlrd 仅产生 pandas 的引擎弃用警告；本次固定 xlrd 2.0.2 转换成功，未伪报无警告。

**这些 UCI 数字不是平台固定案例结果、白板、预写答案或新得分，未放入提交包的数据/计划中。** 提交包 SELFTEST 只记录验证摘要。

## 6. 提交包静态审计

运行 `work/.venv/bin/python -B work/v2-package-audit.py`，并用 Ruby/Psych 实际解析 `SKILL.md` YAML frontmatter。机器报告：`work/v2-package-audit.json`。

- **26 个文件，总计 175529 bytes**；最大 `scripts/analyze.py` 40261 bytes；均低于 50 文件、500KB/文件、2MB 总量。
- 所有文件严格 UTF-8；Python AST 与 JSON 解析通过；YAML name=`design-aware-statistical-analysis`、description 非空（504 字符）。
- 无二进制/NUL、无符号链接、无 `__pycache__`、无凭证模式、无 `/Users/` 个人绝对路径。
- `SUBMISSION.md` 含好任务/好作品/好效果；`GITHUB_URL.txt` 第一行准确为：
  `https://github.com/SPYfighting/academic-skills-in-development/tree/statistical-inference-v2.0.0/skills/design-aware-statistical-analysis`
- 相比 v1：新增仅 `CHANGELOG.md`、`scripts/preflight.py`、`tests/test_preflight.py`；无删除。变更 12 个文件，均属于门控实现、测试计划/流程或对应说明；`scripts/stats_methods.py`、`scripts/discover.py`、`references/methods.md`、`tests/test_pipeline.py`、`requirements.txt` 等 11 个文件保持不变。
- 本地仓库技能副本 `work/academic-skills-in-development/skills/design-aware-statistical-analysis/` 已与候选逐文件 SHA-256 对齐（26/26）；仓库 README/CHANGELOG 已更新。未执行任何 git 命令。

## 7. 限制与回滚条件

- 未平台提交，无法声称 v2 分数、使用增益或相对基础 Agent 的改善；v1 通用摘要没有被用来猜失分点。
- 因明确禁止 git 操作，v2 远端 tag/目录未发布，未做匿名 HTTP 200 验证；填写指定 URL 不等于声称链接现已可访问。
- 预检只验证可见任务行、结构绑定和引用，不能理解科学语义，也不能发现“形式完整但设计错误”的计划。
- paired-long 的独立数值回算仍只覆盖结构/产物；paired-wide 有数值回算。更大稀疏 RxC、混合模型等仍超出范围。
- 若合法计划被系统性误阻、出现任何统计/契约回归、为通过门控而猜设计/单位/配对/方法，或平台实测回退，则回滚到 `outputs/submission/` 的 v1，不继续堆功能。
