# v3 优化方案与假设卡

日期：2026-12-10。状态：第三次提交候选，仅本地制备与验证；未提交平台、未执行 dry-run、未执行任何 git 命令。

## 1. 基线与反馈边界

- 基线包：`outputs/v2/submission/`；Skill/config/run record 版本 `2.0.0`。
- v2 attempt：`152662`，实际得分 **72.6667/100**，相对 v1 attempt `152495` 的 **67.0/100** 提高 **5.6667**，为当前冠军。
- v2 发布 tag：`discussion-drafting-v2.0.0`；发布提交：`5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`。
- 配额按页面保守计为 **2/5**，剩 **3** 次。本候选不占用配额。
- Harbor 摘要仍为 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`，没有分项或逐案失败信息。v3 不从 72.6667 反推评分细则或失分原因。
- v1→v2 已确认有效的唯一变量是公共 `common/output-requirements.md` 的状态归属；v3 保留该修复，不回退正文、evidence 或公共契约行为。

## 2. 代码审计发现的具体缺口

v2 的 `required_artifacts()`（`scripts/discussion_tool.py`）会从结构化契约的 `required_artifacts`/`required_files` 收集附加文件；`command_check()` 也逐个检查这些文件是否存在。可是同一个函数构造 `result_body` 时，把 `artifacts` 固定写为：

```python
"artifacts": ["discussion.md", "result.json"],
```

因此，只要契约增加一个实际存在的附加必需产物，v2 就会同时出现“附加文件已交付、缺失检查通过、`result.artifacts` 却漏记该文件”的内部不一致。这是代码路径和同输入 A/B 可直接复现的**产物清单完整性**缺口，不是根据分数猜测的结论。

## 3. 唯一改动变量

**`result.result.artifacts` 对契约必需产物的登记完整性与真实性。**

从 v2 复制后，运行逻辑只改变这一处：

1. 复用原有 `required_artifacts()` 结果，不扩大或改变必需产物集合；
2. 最终清单包含检查时已实际存在的全部契约必需产物，包括附加文件；
3. 附加必需产物缺失时仍保留原错误、退出码 2 和 `status=failed`，且不把缺失文件列为已交付；
4. 除版本号外，不改变正文、证据、字数、状态判定、公共契约发现、来源三层分类、防御性表达模式、模型工作流或采样。

`README.md`、`SUBMISSION.md`、`CHANGELOG.md`、`NOTICE.md`、`SKILL.md`、`references/contract.md` 与 `docs/REVIEW.md` 只同步该变量及实测记录；`config.json` 只更新版本号；`GITHUB_URL.txt` 只把首行 tag 改为 `discussion-drafting-v3.0.0`。

## 4. 对应评分点与可检验预期

- 直接对应 R4“文章可用性与交付”，以及 S 中任务流程、复现记录对明确交付文件和实际行为的核对。
- **不假设分数增量。** 可检验预期是：同一合成契约要求 `discussion.md`、`result.json`、`delivery_note.txt`，且三个文件都实际存在时，v2 可复现 `success` 但清单只有两项；v3 为 `success` 且清单与实际三个输出文件完全一致。
- 两版正文、evidence 和字数必须一致。缺少 `delivery_note.txt` 时，两版都必须退出 2、`status=failed`；v3 清单不得包含缺失文件。
- v2 的公共契约正/负路径必须保持：公共文档存在时完整运行可为 `success`；结构化契约和公共文档都缺失时仍为 `partial`。

## 5. 验证方案

从题目根目录执行，所有合成正文和运行产物只保存在 `work/`：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v1
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v2
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v3
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py v3
PYTHONDONTWRITEBYTECODE=1 python3 work/v3-tests/run_artifact_manifest_ab.py
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v3/submission/scripts/discussion_tool.py package-check --root outputs/v3/submission
PYTHONDONTWRITEBYTECODE=1 python3 work/v3-tests/audit_package.py
```

- 为复跑原套件，测试驱动只增加 v3 路径/输出目录选择；原 `work/tests/run_representative_tests.py` 与其断言不删改。`run_contract_ab.py` 无参数仍运行原 v2 路径，传入 `v3` 时使用独立输出和日志。
- 新 A/B 覆盖附加产物存在（正向）与缺失（负向），并比较 v2/v3 的正文、evidence、字数、状态和清单。
- 独立包审计采用更严格的十进制上限：50 文件、单文件 500,000 bytes、总计 2,000,000 bytes；另查严格 UTF-8、允许文本类型、NUL/二进制、符号链接、缓存/VCS、凭证形态、正式答案/运行产物、URL 及必需文件。

## 6. 风险与解释边界

- 本改动只保证机器可读清单与实际文件集合一致，不证明附加文件内容或科学正文正确。
- 沿用 v2 对契约产物取 basename 的既有语义，不同时修改路径解析；嵌套路径策略不属于本轮变量。
- 本地没有固定 C01—C03 输入或官方 DeepSeek Harness，不能声称官方三案复现、内容质量提高或分数提高。
- `result.json` 在最终写出前被列为其自身即将生成的交付文件；若写出发生 I/O 异常，命令仍走失败路径，不能把清单解释为跨故障的持久化保证。
- v3 URL 指定的 tag 本轮不发布；远程公开可访问性须由获授权的发布流程另行验证。

## 7. 回滚到 v2 的条件

出现以下任一情况，第三次候选不提交，回滚到 `outputs/v2/submission/`：

1. v1 原回归套件在 v3 任一项失败，或 v2 公共契约正/负路径在 v3 回退；
2. 附加产物存在时，v3 清单仍漏项、列入非契约文件，或正文/evidence/字数出现非预期差异；
3. 附加产物缺失时，v3 不再退出 2/`failed`，或把缺失文件伪列为已交付；
4. 除产物清单、版本和同步说明外，运行时行为出现其他差异；
5. 严格包审计任一检查失败；
6. 若正式结果显示 v3 相对 v2 回退，下一版回到 v2 发布提交 `5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`，区分假设错误与评估波动，不叠加其他改动掩盖回退。
