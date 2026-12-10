# v4 优化方案与假设卡

日期：2026-12-10。状态：第四次定向优化候选，仅本地制备与验证；未提交平台、未执行 dry-run、未执行任何 git 命令。

## 1. 基线与反馈边界

- 基线包：`outputs/v3/submission/`；Skill/config/run record 版本 `3.0.0`。
- v3 attempt：`153155`，实际得分 **74.0/100**，相对 v2 attempt `152662` 的 **72.6667/100** 提高 **1.3333**，为当前冠军；v1 attempt `152495` 为 67.0。
- v3 发布 tag：`discussion-drafting-v3.0.0`；发布提交：`b7719dffd52a547c599db043f69abea86207659f`。
- 配额按页面保守计为 **3/5**。本候选的本地制备不占配额；若之后获授权作为第 4 次提交，提交后必须保留最后 **1** 次。
- Harbor 摘要仍为 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`，没有分项或逐案失败信息。v4 不从 74.0 反推评分细则或失分原因。
- v2 已验证变量是公共 `common/output-requirements.md` 的状态归属；v3 已验证变量是 `result.artifacts` 对契约必需产物的完整、真实登记。v4 必须完整保留这两项行为。

## 2. 审计发现的具体缺口

v3 的 `validate_registry()` 保留 `registry.result_extra`，`command_check()` 也先复制它、再加入标准 result 字段；`SKILL.md` 据此要求执行 Agent 用 `result_extra` 提供契约附加字段。但是 v3 全脚本没有任何读取或核对 `output_contract.required_result_fields` 的路径，最终只检查固定外层字段 `case_id/result/evidence/status/uncertainties`。

因此，真实结构化契约若显式声明一个附加必需 result 字段，而执行者漏填 `result_extra`，v3 仍可能给出 `success` 和空 QA errors。这是同输入 A/B 可直接复现的**必需字段交付完整性**缺口，不是根据 Harbor 分数猜测的结论。

本变量只处理机器可读的 `required_result_fields` 列表；公共 Markdown 中的自然语言要求仍由模型阅读，不把本改动扩张成对任意文本的字段猜测。

## 3. 唯一改动变量

**真实 `output_contract.required_result_fields` 显式声明字段在最终 `result` 中的存在性检查。**

从 v3 复制后，运行逻辑只改变这一处：

1. 遍历已经发现的结构化 `output_contract`，收集其中所有 `required_result_fields` 列表里的非空字符串字段名并排序去重；不新增别名、不推断自然语言要求。
2. 保持原有“`result_extra` 先进入、标准字段后写入”的组装顺序，再检查每个显式声明字段是否存在于 `result_body`。
3. 缺少一个或多个声明字段时，在现有 `errors` 中加入 `Required result fields are missing: ...`，沿用现有机制写出结构化 `result.json`、设置 `status=failed` 并退出 2。
4. 字段已经由标准字段或 `result_extra` 提供时，正常交付；只检查键存在，不改写字段值，也不声称验证其科学语义。
5. 除版本号外，不改变正文、evidence、数值、字数、公共契约状态、`result.artifacts`、产物发现/存在性检查、来源三层分类、防御性表达模式、模型工作流或采样。

`README.md`、`SUBMISSION.md`、`CHANGELOG.md`、`NOTICE.md`、`SKILL.md`、`references/contract.md` 与 `docs/REVIEW.md` 只同步该变量及实测记录；`config.json` 只更新版本号；`GITHUB_URL.txt` 只把首行 tag 改为 `discussion-drafting-v4.0.0`。

## 4. 对应评分点与可检验预期

- 直接对应 R4“文章可用性与交付”，以及 S 中任务流程、复现记录对实际契约字段和实际行为的核对。
- **不假设分数增量。** 可检验预期是：同一合成契约声明 `required_result_fields=["discussion", "word_count", "delivery_summary"]`，未提供 `delivery_summary` 时，v3 可复现 `success` 且没有 QA error，v4 为退出 2/`failed` 并准确报告该字段；正文、evidence 和产物清单不变。
- 通过 `result_extra` 提供 `delivery_summary` 时，v3/v4 均为 `success`；v4 的完整 result body、evidence、正文、字数和 `result.artifacts` 必须与 v3 一致。
- 未声明 `required_result_fields` 的全部继承案例必须保持原行为；v2 公共契约正/负路径与 v3 附加产物正/负路径不得回退。

## 5. 验证方案

从题目根目录执行，所有合成正文和运行产物只保存在 `work/`：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v1
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v2
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v3
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v4
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py v3
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py v4
PYTHONDONTWRITEBYTECODE=1 python3 work/v3-tests/run_artifact_manifest_ab.py
PYTHONDONTWRITEBYTECODE=1 python3 work/v3-tests/run_artifact_manifest_ab.py v4
PYTHONDONTWRITEBYTECODE=1 python3 work/v4-tests/run_required_result_fields_ab.py
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v4/submission/scripts/discussion_tool.py package-check --root outputs/v4/submission
PYTHONDONTWRITEBYTECODE=1 python3 work/v4-tests/audit_package.py
```

- 为复跑继承套件，测试驱动只增加 v4 路径、独立输出目录和日志选择；原 `work/tests/run_representative_tests.py` 与其断言不删改。
- `run_contract_ab.py` 保留原 v2 默认路径，显式运行 v3/v4；`run_artifact_manifest_ab.py` 保留原 v3 默认路径，显式运行 v4，完整复跑 v3 继承行为并验证 v4 未回退。
- 新 A/B 覆盖声明字段存在（正向）与缺失（负向），并逐字段比较完整 result body、正文、evidence、字数与产物清单。
- 另做 AST/JSON 语法检查、v3→v4 精确差异范围检查和独立严格包审计。包审计采用十进制上限：50 文件、单文件 500,000 bytes、总计 2,000,000 bytes；另查 UTF-8、文本类型、NUL/二进制、符号链接、缓存/VCS、凭证、正式答案/运行产物、URL 与必需文件。

## 6. 风险与解释边界

- 本改动只保证显式声明的 result 字段键存在，不保证其值非空、类型正确或科学语义充分；这些属于后续独立变量，不在本轮同时扩展。
- 仅支持精确键 `required_result_fields`，不把所有名为 `required_fields` 的列表擅自解释为 result 字段，也不改变固定外层字段契约。
- 本地没有固定 C01—C03 输入或官方 DeepSeek Harness，不能声称官方三案复现、科学质量提高或分数提高。
- 测试中的 `delivery_summary` 和正文均为明确标注的合成材料，不是官方答案；所有运行输出留在 `work/`。
- v4 URL 指定的 tag 本轮不发布；远程公开可访问性须由获授权的发布流程另行验证。

## 7. 回滚到 v3 的条件

出现以下任一情况，第四次候选不提交，回滚到 `outputs/v3/submission/`：

1. 任一原代表性回归、公共契约状态路径或附加必需产物清单/失败路径在 v4 回退；
2. 声明字段缺失时，v4 仍 `success`、未退出 2、未准确报告字段名，或错误删除/改写其他字段；
3. 声明字段已通过 `result_extra` 提供时，v4 仍失败，或完整 result body、正文、evidence、数值、字数、产物清单出现非预期差异；
4. 未声明 `required_result_fields` 的现有案例出现除版本/run record 外的行为变化；
5. 除该字段存在性检查、版本和同步说明外，运行时行为出现其他差异；
6. 严格包审计任一检查失败；
7. 若正式结果显示 v4 相对 v3 回退，下一版回到 v3 发布提交 `b7719dffd52a547c599db043f69abea86207659f`，区分假设错误与评估波动，不叠加其他改动掩盖回退。
