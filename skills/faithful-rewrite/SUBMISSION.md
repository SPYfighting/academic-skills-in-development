# 好任务

本 Skill 面向编辑已经圈定编号段落的科研写作保真改写任务。典型输入是包含 E01–E08（或更多）编号、黄色高亮和原生批注的 Word 稿；期望产出是可直接替换的整段文本，以及能回查到原稿的保真核对表。

它处理套话、重复、机械结构、空泛评价、无证据拔高和外推，但不处理未编号段落，不补造科学事实、数据、引文或软件运行状态，也不把方案、构造示例、参与者自述或解释写成已完成研究。这个任务值得做，因为“改得更像人写”与“保持研究含义”必须同时成立，单纯删词或同义替换都会损害其中一项。

# 好作品

前三轮 attempt 分别为 `150516` 53 分、`150662` 58.33 分、`150916` 58.33 分。第四版 v1.3.0 的 attempt `151064` 因平台沙箱 `ConnectRefused` 未评分，同版重试 `155005` 得 **61.0**。v1.3.1 只修正文档中的一个冲突：不再授权模型替作者校正科学论断，而要求保留原命题与结论强度，通过命题重排、拆并句和句法改善表达；脚本、配置、词表与检查次数不变。

入口为 `SKILL.md`，流程分为抽取、诊断、改稿、检查与交付五步：

- `scripts/extract_targets.py` 读取 case JSON、`/input/task.md`、共用任务、共用输出要求、`output_contract` 与 Word OOXML，核对 SHA-256，抽取编号段落、高亮、批注、表格、上下文、内容控件标签和锁定文本，并立即写入统一字段骨架。
- `scripts/build_result.py` 读取 `edits.json`，检查目标覆盖、空替换、锁定文本、数字、引文、研究状态词、限定词、语言、长度、套话残留和更强论断措辞，生成 `result.json` 与 `result.md`。
- `config.json` 固定版本、预算、路径和双语检查词表。
- `references/fidelity-protocol.md` 规定研究状态、证据归属、比较方向、否定范围、结论强度等语义保护规则。
- `references/ai-patterns.md` 提供 21 类 AI 表达模式、改写动作和保真禁区。
- `references/examples.md` 提供方案、生态性状方向/例外/零模型、参与者自述与互动序列、虚假对比、防御性免责和中文冗余句式的短合成示例。

第四版保留第三版的全部执行与保真机制，新增 `pattern_code`、细粒度模式分类和第二遍 pattern sweep。模式清单只用于诊断，不授权补造事实、删除必要限定或增强结论。

调用方式：

```bash
python3 /skills/weekly-skill/scripts/extract_targets.py /input/case.json --work /app/work --out /app/output
# 按 SKILL.md 的 schema 写 /app/work/edits.json
python3 /skills/weekly-skill/scripts/build_result.py --work /app/work --out /app/output
```

脚本只依赖 Python 3.8+ 标准库，不联网，不修改原 Word。输出保留 `case_id/result/evidence/status/uncertainties`，并在 `result` 中同时提供 `passages`、`rewrites`、`fidelity_checklist` 与 `fidelity_table`，便于机器和人工核对。

# 好效果

第四版实际完成了一个 9 目标综合合成案例、C01-like/C02-like/C03-like 三个各 8 目标的聚焦案例，以及一个 8 目标 AI-pattern 案例，覆盖中文与英文、计划状态、设计值、构造示例、参与者自述、互动顺序、引文归属、锁定文本和“已清楚可原样保留”的分支。运行结果：

- 正确抽取 E01–E09，识别批注、高亮、上下文和 2 个锁定片段；
- 交付 9 段替换稿、34 条详细保真核对记录和 9 条逐目标保真摘要；
- 综合案例与三个聚焦案例均为 0 错误、0 未解释警告；重复数字压缩等差异由 `deleted (repeat)` 记录或 `review_note` 自动解释，最终状态为 `success`；
- 额外验证了锁定文本丢失、数字改变、目标缺失和 Word 材料缺失四类失败路径，均能给出明确定位或 `unable_to_determine` 骨架，不编造文本。
- 编号变体测试通过：裸 `E01`、`【E02】`、批注首编号 `E03` 均能识别，要求表中的 `E01—E03` 范围不会误判为目标。
- 聚焦案例验证了性状方向、种子质量例外、零模型比较、机制未验证状态、参与者自述与互动序列、构造示例和外推边界。
- AI-pattern 案例验证了虚假对比、重复收尾、三段式、限定词堆叠、借权威、防御性免责、必要限制、中文冗余动词和已知施事者恢复；主要模式均记录在 `pattern_code`。
- 需求读取测试确认 `task.md`、共用任务、共用输出要求和 `output_contract` 均进入 `targets.json`；待复核测试仍正确返回 `partial`。

限制：公开下载未包含题面声明的官方 P01 Word，因此无法完成官方 P01 的实稿运行记录；提交中的 `P01_RUN_RECORD.md` 如实记录该缺失，并只把上述合成案例作为替代 smoke test，不冒充 P01。词法检查不能证明语义保真，最终仍依赖逐段核对表和评审判断。
