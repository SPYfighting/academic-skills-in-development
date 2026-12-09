# 首次基线实际验证记录

日期：2026-12-09。所有案例均为脚本生成的合成数据，不是平台正式案例或答案。

## 环境

在本题 `work/.venv` 安装并实际运行：Python 3.12.14、NumPy 2.5.5、pandas 3.1.2、SciPy 1.18.1、statsmodels 0.15.0、Matplotlib 3.11.2、pytest 9.2.0。首次依赖安装在 120 秒超时后通过延长超时完成；最终测试不依赖系统 Python 中缺失的 pandas/SciPy/statsmodels。

## 最终执行命令

在本题目录执行，使用 `set -euo pipefail` 防止中间失败后继续：

```bash
export PYTHONDONTWRITEBYTECODE=1
work/.venv/bin/python -B -m pytest -q outputs/submission/tests/test_pipeline.py
work/.venv/bin/python -B outputs/submission/tests/run_scenarios.py --root work/scenarios
work/.venv/bin/python -B outputs/submission/scripts/discover.py --input outputs/submission/examples/minimal --work work/minimal_run
work/.venv/bin/python -B outputs/submission/scripts/analyze.py --input outputs/submission/examples/minimal --work work/minimal_run --output work/minimal_output --plan outputs/submission/examples/minimal/analysis_plan.json
work/.venv/bin/python -B outputs/submission/scripts/verify.py --output work/minimal_output --plan outputs/submission/examples/minimal/analysis_plan.json
```

最终结果：9 个单元测试全部通过；7 个端到端场景全部达到预期状态且 QA 通过；最小示例 `completed`、`contract_gaps=[]`，14 项独立 QA 全通过。Matplotlib 首次在可写 work 目录构建字体缓存，不影响结果。

## 场景结果

| 场景 | 方法 | 状态 | QA |
|---|---|---|---|
| independent | Welch t | completed | 12/12 |
| multi | auto → classic ANOVA + Tukey | completed | 8/8 |
| paired | paired t，宽表 | completed | 9/9 |
| paired_long | paired t，长表配对映射 | completed | 6/6 |
| categorical | auto → 2×2 Fisher exact | completed | 6/6 |
| small_zero_variance | Welch 无法估计 | partial / limited，分析退出码 2 为预期 | 6/6；不生成 p |
| sqlite | 任务指定 Student t，只读 SQLite | completed | 8/8 |

原始汇总：`work/scenarios/summary.json`。最小示例 QA：`work/minimal_output/qa.json`。运行报告：`work/minimal_output/report.md`。

## 至少一个结果的独立回算

最小例 A=[1,2,3,4]，B=[3,4,5,6]（一条完全重复按任务授权删除；一个空测量按分析口径排除）。`verify.py` 不复用 `stats_methods.py` 的 Welch 函数，而从清洗 CSV 以 NumPy/SciPy 分布函数重新计算：

- mean(A)−mean(B) = −2 mm；
- 两组样本方差均为 5/3，SE = sqrt((5/3)/4+(5/3)/4)；
- t = −2.1908902300206647；Welch df = 6；
- 双侧 p = 0.07098765432098761；
- 95% Welch CI = [−4.233714695164714, 0.23371469516471377]。

与 `work/minimal_output/analysis/compare.json` 一致。Hedges g=−1.3471246421591014，近似非中心 t 95%CI [−2.72499294952353, 0.10835513871183643]；没有把 p≥0.05 解释为等效。

## 开发中发现并修复的问题

- 零方差 limited 解释初版漏掉单位不明提示，已补充并由失败测试转为通过。
- 场景脚本初次重复运行遇到目录和 SQLite 表已存在，已改为幂等覆盖合成输入；最终严格模式重跑通过。
- 描述统计初版按组行显示全表 missing，已新增 `missing_in_group`，A=0、B=1，同时保留全表 missing=1。
- 原契约含 case_id 时初版可能误报缺口，已加入不可伪造的真实 case_id 默认映射，并在所有场景契约中回归验证。

## 提交包静态自检

使用 Python 对 `outputs/submission` 递归检查严格 UTF-8、NUL/二进制迹象、Python AST、JSON 解析、凭证 token 模式、文件数/单文件/总字节和符号链接，并用 Ruby/Psych 实际解析 YAML frontmatter。结果：21 个文件，总计 133827 bytes，最大 `scripts/analyze.py` 37371 bytes；无符号链接、无凭证模式，AST/JSON/YAML 全通过；`GITHUB_URL.txt` 第一行与指定 URL 完全一致；`SUBMISSION.md` 含好任务/好作品/好效果三个标题。

## 已知限制

- 未运行平台固定 Concrete/Iris/Wine 正式案例，未产生平台分数或基础 Agent 对照。
- 未 git push，故指定 GitHub 分支目录的作品存在性和匿名 HTTP 200 尚未验证。
- 数值 QA 对 paired t 仅独立回算宽表；长表测试覆盖配对映射、状态和结构，尚无独立数值回算分支。
- Fisher exact 仅 2×2；更大稀疏表只给 chi-square 与近似警告。区间方法明确标注为 Welch/t、非中心 t 近似或 percentile bootstrap，不声称与其他软件默认完全一致。
- 依赖 Agent 正确读取真实任务并填写设计/单位/契约映射；结构 QA 无法证明科学设计正确。
