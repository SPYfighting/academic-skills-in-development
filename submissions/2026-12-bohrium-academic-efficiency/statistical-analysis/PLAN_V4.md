# v4 优化方案与假设卡

日期：2026-12-10。范围仅为本题第四次定向优化候选的本地制备；**禁止平台提交、禁止 git 命令、不得修改其他题目**。

## 1. 基线、回退复盘与反馈边界

- v1 attempt `152499` = **69.3333**；v2 attempt `152665` = **70.0**，相对 v1 **+0.6667**，是当前冠军；v3 attempt `153159` = **69.6667**，相对 v2 **−0.3333**。
- v3 的唯一变量是逐分析、数值绑定的结构化解释卡及 QA。解释卡变量按题意记为**未转化增益**；一次回退不能证明解释卡本身造成了扣分，也不能排除评估波动或实现与固定案例的交互。Harbor 摘要没有分项，不能臆测具体失分点。
- 按串行迭代与回退规则，v4 只从当前冠军 `outputs/v2/submission/` / `statistical-inference-v2.0.0` 复制；不继承 v3 的 `scripts/interpretation.py`、解释卡 QA 或解释卡运行产物。v3 目录和记录原样保留归档，不覆盖、不删除。
- 配额按已用 **3/5** 保守处理；本候选制备不占次数，仍保留第 4 次定向优化机会及最后 1 次收尾机会。本轮不调用平台、不 dry-run、不生成 attempt/bundle。

## 2. v2 实现审计与具体缺口

审计 `outputs/v2/submission/scripts/verify.py` 可见：

1. `verify_paired()` 在 `design != "paired_wide"` 时直接返回，因此 `paired_long` 不进入数值回算。
2. paired-wide 的 completed paired-t 至少独立复核 statistic、p 和均值；paired-long 在 7 类场景中仅有 cleaned/table/artifact/report/preflight 等结构与产物检查。
3. `analyze.py` 的 paired-long 执行已明确按 `subject_id`、`condition_before`、`condition_after` 映射并计算 after−before；缺口在**交付后的独立复核**，不是统计执行公式本身。
4. v2/v3 验证记录也明确把“paired-long 独立数值回算仍只覆盖 paired-wide”列为限制，故该缺口具体、已知、可复现。它不是平台实际扣分证据。

不采用改变检验选择、公式、CI、多重比较、预检门控、设计/单位/配对原则或解释文本的备选变量，因为这些既没有分项反馈支持，也会破坏单变量归因。

## 3. 唯一变量

**仅为 completed 的 paired-long paired-t 加入独立数值复核与 QA，并加入对应的正负测试。**

实现边界：

1. 只修改 `scripts/verify.py`：从清洗后的长表独立重建 subject-condition 配对，检查重复 subject-condition 与两个条件的存在性，按明确的 `condition_after − condition_before` 形成差值。
2. 独立复算并检查 `n_pairs`、t、df、双侧 p、均值差及其 95% CI 两端、Cohen dz 点估计，以及 `post minus pre` 方向声明；容差沿用现有 `close()` 的 `1e-9`。
3. 新增 `tests/test_paired_long_qa.py`：真实执行 discover → gated preflight → analyze → verify；正向独立回算，负向直接篡改实际 `result.json` 中的统计量、p、CI 下限和方向，要求 verify 退出 1 且对应 QA 失败。
4. 文档只同步新 QA 范围、实测和版本 URL。

**明确不变**：`analyze.py`、`stats_methods.py`、`discover.py`、`preflight.py`、全部既有统计/预检测试及 `run_scenarios.py` 不变；不改统计执行结果、统计公式、检验选择、预检门控、设计/单位/配对/端点/排除原则或解释文本；不继承 v3 解释卡。

## 4. 可检验假设

相对 v2，同一输入应满足：

- paired-long QA 新增 9 项数值/方向检查，从 10 项增至 19 项；其余 6 类场景 QA 数不变。
- 正确的 paired-long 结果全部通过；真实篡改 statistic、p、CI 或方向会被对应检查检出。
- v2 的 9 项统计单测、5 项预检测试和 7 类端到端场景全部保持通过；小样本零方差和 SQLite 显式方法优先级不回归。
- v2/v4 对同一输入的全部既有分析字段、逐分析落盘 JSON 和报告/解释字节完全一致，不允许新增、删除或改变分析字段。
- 本地非官方 UCI 36 项独立回算尽可能全部通过。

这是一项关于**paired-long 数值可核验性与篡改检出**的假设，不是统计能力或平台涨分保证，也不能由本地测试证明相对基础 Agent 的增益。

## 5. 验证设计

- 原样复跑 v2 的 `tests/test_pipeline.py`（9 项）、`tests/test_preflight.py`（5 项）和 `tests/run_scenarios.py`（7 类）。
- 新增 5 项 paired-long 测试：1 项正向独立数值回算，4 项真实篡改负向测试。
- 让 v2 在 v4 场景、最小例和 UCI 的**完全相同输入目录**重跑；对 15 个分析的每个 v2 既有字段及所有嵌套数值精确比较，同时比较保存的 analysis JSON 与报告/解释文本。
- 只在本题 `work/` 复用既有本地 UCI 验证输入，独立脚本不导入统计内核，回算 Pearson、ANOVA/Tukey、Kruskal/Holm；不称为平台正式案例、白板或答案。
- 严格审计文本文件数、单文件/总大小、UTF-8、符号链接、二进制、缓存、凭证、个人路径、正式答案/运行产物、Python AST/JSON/YAML、指定 URL 和 v2→v4 文件差异。

## 6. 风险与限制

- 数值 QA 能发现结果与清洗长表不一致，但不能证明 Agent 提供的设计、单位、条件标签或科学方向本身正确。
- 本变量仅覆盖 completed paired-long paired-t；paired-long Wilcoxon、paired-wide CI、其他模型的全字段独立回算仍非本轮范围，避免扩大变量。
- 本地 UCI 输入和任务是已有自写非官方验证材料，不是平台固定案例；36 项通过不代表正式案例表现。
- 指定 v4 tag/目录因禁止 git 操作而未发布，填写 URL 不代表远端已可匿名访问。

## 7. 回滚条件与基线

出现以下任一情况，回滚到未修改的 `outputs/v2/submission/` / `statistical-inference-v2.0.0`：

1. 任一 v2 既有分析字段或统计数值变化，或报告/解释文本变化；
2. 9+5 继承单测、7 类场景、最小例或 UCI 独立回算回归；
3. paired-long 正确结果误报，或 statistic/p/CI/方向真实篡改未被检出；
4. 新 QA 改变执行门控、统计公式、设计/单位/配对原则、显式方法优先级，或把 limited/failed 包装成成功；
5. 包审计失败，引入 v3 解释卡、正式答案、个人运行依赖、凭证、二进制或超限；
6. 若未来平台实测 v4 低于 v2，且无法区分评估波动与实现回归，则停止堆功能并保留 v2 冠军；最后 1 次只做稳定性收尾。
