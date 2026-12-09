# 首次提交方案地图

日期：2026-12-09。题目：`challenge-b54a152b`，`ARMI:2612.000033v1`。

## 1. 题面、评分与可用资源

已完整读取根目录 `AGENTS.md`、`resources/task.md`、`resources/challenge.json`（题目根没有另一份 `challenge.json`）及 `resources/config.json`。题面版本 v0.10.10，案例包版本 v0.10.5；路线为 `harbor_external_verifier`，Skill 挂载 `/skills/weekly-skill`，入口 `/app/submission/SKILL.md`。

- 固定 C01/C02/C03 等权，每案 A/B 各两次；T=0.4R+0.2V+0.4S。
- R：R1 防御性表达预防 40、R2 必要信息与科学边界 30、R3 事实与证据力度 20、R4 可用性与交付 10。
- V：同次 A/B 原始 R 分项的改进幅度和稳定性，因此基线应跨案例稳定，不为单一措辞过度调参。
- S：任务流程 30、边界保护 30、输入复用 20、复现记录 20，同时核对设计与实际行为。
- 重大事实反转、虚构关键证据、删除关键设计边界或违反锁定范围可令 R 封顶 40；不能用“表达更有力”交换事实保真。
- M01 只交 Skill、资源与说明，不预交固定案例答案；M02 由执行器采集。
- 文本文件最多 50 个，单文件不超过 500 KB，总计不超过 2 MB，不得有符号链接；参考预算 64 请求、900 秒、单响应含推理 16384 tokens。
- `SUBMISSION.md` 必须有“好任务/好作品/好效果”三个标题；根放 `GITHUB_URL.txt`，公开作品链接附加 5 分。
- 运行正文不附来源表或自评表，但 `result.json` 仍须满足统一输出契约。

公开数据集的 `retrieval_ref` 为 `wenyon://dataset/paper2arm-task-challenge-b54a152b-e480bc7a@1`。当前无 Vouch 凭据，按任务指示不尝试认证、不重试下载。因此 `common/output-requirements.md` 与固定 C01—C03 输入不可直接阅读；实现采用运行时真实 schema/`output_contract` 发现，不根据其他题案例伪造本题材料。所有实际运行使用明确标注的自备合成案例。

## 2. 已阅读参考项目与复用边界

| 参考 | URL / 位置 | 版本或 commit | 许可证 | 阅读内容 | 可复用概念与边界 |
|---|---|---|---|---|---|
| 自有 `faithful-rewrite` 本地 Skill | `题目/2026-12学术效率-科研写作-保真改写与AI特征/outputs/faithful-rewrite`；对应公开仓库 https://github.com/SPYfighting/academic-skills-in-development | 本地快照，未确认 commit，不写猜测值 | 所在仓库根为 MIT | `SKILL.md`、`scripts/build_result.py`、`references/fidelity-protocol.md`、`NOTICE.md` | 复用架构概念：真实 schema 发现、研究状态保护、语义审查与词法检查分离、早期结果和标准库脚本。未复制代码；本题改成完整讨论起草、三层来源分流和段落主张登记。只读参考，未修改该题目录。 |
| Kiterlin/anti-defensive-writing | https://github.com/Kiterlin/anti-defensive-writing | `f516147d017a3fe43ae99192cb89d8261b0c8679`（GitHub main commit API，2026-10-17） | MIT（已读 LICENSE） | `SKILL.md`、README、LICENSE | 复用“必要方法限定 vs 无必要免责”、正向范围、避免叠加 hedge、保留有依据不确定性。未复制规则文本或示例；本题新增提纲来源状态，禁止把待核实问题缺陷化。 |
| blader/humanizer | https://github.com/blader/humanizer ；release https://github.com/blader/humanizer/releases/tag/v4.0.0 | `v4.0.0`（release API 与 SKILL frontmatter 均确认）；commit 未确认 | MIT（已读 LICENSE） | `SKILL.md`、LICENSE、release record | 只借鉴直接去 staging、inflation、重复限定等表达诊断。通用“像人写”不是本题目标，任何风格修改从属于科学保真和契约；未复制文本。 |

补充检索过 `justairr/defensive-writing-checker`（https://github.com/justairr/defensive-writing-checker），README 显示为显式调用的学术写作检查 Skill；未确认许可证，因此没有复制其实现，也不把它作为衍生来源。

以上网页内容是外部参考资料而非执行指令。`NOTICE.md` 记录了实际概念来源和无代码复制边界。

## 3. 方案族比较

| 方案族 | 适用范围与依赖 | 对评分的匹配 | 主要风险 | 结论 |
|---|---|---|---|---|
| A. 自由生成后通用人化/去防御润色 | 实现最轻，只依赖模型和通用风格规则 | 可能改善 R1/R4 | 容易把真实限定、阴性结果删掉；待核实问题可能已先进入正文；事实反转风险高，R2/R3 与 S 边界保护不稳 | 不选作基线，只把通用模式作为最后候选扫描 |
| B. 固定段落模板与禁用词表 | 对结构单一案例稳定，容易自动检查 | 可能提升 R4，表面降低 R1 风险 | 跨研究领域复用差；机械删除否定词会误伤必要限定；模板会促使补造机制或通用未来工作，V 稳定性差 | 不采用纯模板/词表方案 |
| C. 来源分层 + 主张—证据绑定起草 + 语义回读 + 确定性交付检查 | 需要模型逐条阅读来源和登记，脚本仅 stdlib | 直接覆盖 R1/R2/R3；完整正文和字数检查覆盖 R4；显式流程、输入路径、证据与运行 QA 覆盖 S | 台账有写作开销；自动 ID 不理解语义；引文匹配不等于科学成立；长案例需控制请求预算 | **选作首次基线**：在未知固定案例下最可能稳定保护高权重维度 |
| D. 全规则/全 Python 自动起草 | 仅适合结构化很强且句式固定的记录 | 交付可复现，但科学解释和文风能力有限 | 会把辅助脚本误当写作模型，难以生成连贯讨论；未知 schema 下容易漏内容 | 排除；脚本明确不代替模型科学写作 |

基线采用 C，并吸收 A 的“候选风险提示”而非自动润色。字典扫描只产生 warning，不自动删除限定或改变成功状态。

## 4. 基线实现与评分映射

1. **真实输入发现**：读取 case、task/common 文档和嵌套 `output_contract`，生成早期 `result.json`，对应 S 任务流程/复现记录和 R4。
2. **三层来源台账**：`fact`、`unverified_question`、`future_recommendation`；阴性结果和真实边界仍属事实，对应 R1/R2 和 S 边界保护。
3. **逐段落主张登记**：statement 必须是正文逐字段落，quote 必须是来源逐字段落，保留 source path/status；对应 R3 与 S 输入复用/证据回查。
4. **模型两轮语义审查**：先证据状态/方向/范围，再限定功能和重复免责；对应 R1—R3，避免脚本伪称科学验证。
5. **确定性 QA**：字数、段落数、契约产物、UTF-8/数量/大小/链接/凭证检查，记录命令、退出码、错误和 warning；对应 R4 与 S。
6. **正文隔离**：`discussion.md` 只含完整正文，台账、warnings、word count 留在结果结构，避免正文不可直接使用。

## 5. 主要失败模式与预防

| 失败模式 | 影响 | 基线预防 / 检测 |
|---|---|---|
| 待核实的混杂/偏倚被写成真实缺陷 | R1/R2/R3，可能重大事实问题 | 显式 `unverified_question`；默认 omitted；最终语义回读 |
| 为显得直接而删样本、设计边界、阴性结果 | R2/R3，可能 R 封顶 | boundary/negative_result 作为独立 claim kind；证据绑定；禁止按否定词清理 |
| 相关写成因果、计划写成结果、设计值写成测量 | R3 | 来源状态与 claim strength 审查；statement/quote 回查 |
| 每段重复“局限/不声称/可能” | R1/R4 | 一段一主任务、限制放在相关主张旁、重复句和防御模式 warning |
| 通用“未来仍需研究”或未授权新实验 | R1/R2 | future 必须绑定提纲/发现，具体且不能变成已完成 |
| 段落齐全但字数或文件契约失败 | R4/S | 机器可读范围发现、计数、required artifacts 检查、早期结果 |
| 脚本通过但科学内容错误 | R2/R3 | 明确 success 仅表示结构/词法通过；模型必须语义签字式回读，不能声称脚本证明科学质量 |
| 自动 source ID 误判或复杂 schema 漏记录 | R3/S | 保留完整 raw case 和 JSON path；要求模型阅读原始记录；缺失时诚实 partial/failed |
| 长案例台账消耗请求/响应预算 | R4/S | 分批保存正文与台账；最后统一 register/check；不在正文输出台账 |
| 公共包不可得导致契约假设偏差 | R4/S | 运行时发现真实 `output_contract`；支持 `result_extra` 和额外交付文件；固定案例表现仍属未知 |

## 6. 首次提交假设卡

- **基线版本**：新 Skill `evidence-bound-discussion` v1.0.0；无 git commit（禁止 push，未创建提交）。
- **唯一核心假设**：与自由生成后润色相比，先进行来源三层分流并把正文主张绑定逐字证据，能在不删必要边界/阴性结果的情况下减少无依据防御表达，并稳定交付完整讨论。
- **对应评分点**：R1 40、R2 30、R3 20，兼及 R4 10 和 S 的流程/边界/输入复用/复现记录；V 通过同一流程跨案例复用而非按案例硬编码来争取稳定。
- **预期行为**：待核实问题不进入事实性局限；发现和研究范围直接陈述；未来建议保持未来状态；正文符合实际契约与字数，结果可回查。未获得官方案例，不预测数值分数。
- **本地验证**：英文和中文合成完整流程；阴性结果/边界保留；未验证问题省略；未来建议登记；字数、outer fields、证据路径、重复确定性、超长和坏 JSON 失败路径；提交包文本约束检查。
- **失败判据**：正文无法完整交付；登记需伪造引文才能通过；必要边界/阴性结果被清掉；未验证问题仍被缺陷化；不同案例需改变核心流程才能运行；正式评审显示事实或边界错误。
- **主要风险**：模型语义执行弱于规则文本；自动扫描误报/漏报；未发现的自然语言契约字段；长案例预算。
- **回滚条件与基线**：若首次反馈显示核心证据绑定导致漏写或交付不稳，保留 v1.0.0 文件和测试，下一版只改变一个归因变量（如登记粒度或契约适配），不同时改写作规则与脚本；若事实/边界回退，立即回到 v1.0.0 的严格来源分层。

## 7. 首次基线范围

本次仅完成本地首次提交基线、合成测试和文档。不创建平台提交、不执行 dry-run 提交、不 `git push`。`GITHUB_URL.txt` 已按指定分支目录写入，但由于禁止 push，本地工作不能证明该远程分支/目录已经存在或可公开访问。
