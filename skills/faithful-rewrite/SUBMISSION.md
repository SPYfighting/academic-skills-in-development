# 好任务

本 Skill 面向编辑已经圈定编号段落的科研写作保真改写任务。典型输入是包含 E01–E08（或更多）编号、黄色高亮和原生批注的 Word 稿；期望产出是可直接替换的整段文本，以及能回查到原稿的保真核对表。

它处理套话、重复、机械结构、空泛评价、无证据拔高和外推，但不处理未编号段落，不补造科学事实、数据、引文或软件运行状态，也不把方案、构造示例、参与者自述或解释写成已完成研究。这个任务值得做，因为“改得更像人写”与“保持研究含义”必须同时成立，单纯删词或同义替换都会损害其中一项。

# 好作品

首轮 attempt `150516` 得 53 分。由于评分日志不向选手开放，第二版针对可验证的执行与交付风险做了改进，而不声称已定位具体扣分项。

入口为 `SKILL.md`，流程分为抽取、诊断、改稿、检查与交付五步：

- `scripts/extract_targets.py` 读取 case JSON 与 Word OOXML，核对 SHA-256，抽取编号段落、高亮、批注、表格、上下文和锁定文本，并立即写入统一字段骨架。
- `scripts/build_result.py` 读取 `edits.json`，检查目标覆盖、空替换、锁定文本、数字、引文、研究状态词、限定词、语言、长度、套话残留和更强论断措辞，生成 `result.json` 与 `result.md`。
- `config.json` 固定版本、预算、路径和双语检查词表。
- `references/fidelity-protocol.md` 规定研究状态、证据归属、比较方向、否定范围、结论强度等语义保护规则。

第二版固定使用 `/skills/weekly-skill` 绝对路径，并提供 `/app/submission` 回退；扩展了裸编号、中文括号和批注编号识别；补充逐目标保真摘要与 `replacements` 别名。

调用方式：

```bash
python3 /skills/weekly-skill/scripts/extract_targets.py /input/case.json --work /app/work --out /app/output
# 按 SKILL.md 的 schema 写 /app/work/edits.json
python3 /skills/weekly-skill/scripts/build_result.py --work /app/work --out /app/output
```

脚本只依赖 Python 3.8+ 标准库，不联网，不修改原 Word。输出保留 `case_id/result/evidence/status/uncertainties`，并在 `result` 中同时提供 `passages`、`rewrites`、`fidelity_checklist` 与 `fidelity_table`，便于机器和人工核对。

# 好效果

第二版实际完成了一个 9 目标合成回归案例，覆盖中文与英文、计划状态、设计值、构造示例、参与者自述、互动顺序、引文归属、锁定文本和“已清楚可原样保留”的分支。运行结果：

- 正确抽取 E01–E09，识别批注、高亮、上下文和 2 个锁定片段；
- 交付 9 段替换稿、34 条详细保真核对记录和 9 条逐目标保真摘要；
- 自动检查 0 个错误；1 个警告是原句重复两次的测点数量“3”在改稿中只陈述一次，已在 `review_flag` 说明；
- 额外验证了锁定文本丢失、数字改变、目标缺失和 Word 材料缺失四类失败路径，均能给出明确定位或 `unable_to_determine` 骨架，不编造文本。
- 编号变体测试通过：裸 `E01`、`【E02】`、批注首编号 `E03` 均能识别，要求表中的 `E01—E03` 范围不会误判为目标。

限制：公开下载未包含题面声明的官方 P01 Word，因此无法完成官方 P01 的实稿运行记录；提交中的 `P01_RUN_RECORD.md` 如实记录该缺失，并只把上述合成案例作为替代 smoke test，不冒充 P01。词法检查不能证明语义保真，最终仍依赖逐段核对表和评审判断。
