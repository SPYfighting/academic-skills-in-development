# 好任务 — Skill identity

- Slug：`evidence-bound-bilingual-terminology`
- Tag：`evidence-bound-bilingual-terminology-v1.0.0`
- Domain：单细胞转录组数据整合与细胞类型注释
- Run：`python3 scripts/terminology.py --input <source-only-input.json> --curation <revision-free-agent-curation.json> --revision-requests <post-raw-revision-requests.json> --output <output-dir>`，再用 `scripts/qa.py` 带同样三个输入独立核验。C01/C03 旧表输入无需单独 curation/revision-requests；安装后的完整命令见 `SKILL.md`。
- Entry：`SKILL.md`；`scripts/terminology.py`；`scripts/qa.py`。
- Dependencies：Python 3 standard library only；replay 无网络依赖。
- GITHUB_URL：根文件第一行记录指定 tag 的不可变目标 URL；本地交付未推送，URL 尚未公开验证。

## 典型输入

- **C02 新建库**：声明研究子领域、目标收录数和概念主题；提供带来源卡、DOI、实际阅读范围及短摘录的 source-only `input.json`。本例为 5 篇文献、22 条短摘录、7 个主题。Agent 阅读后另写不含 revisions 的 `curation.json`，先产出 `raw-output/`，复核后才写绑定哈希的 `revision-requests.json`。
- **C01 旧表审核**：一个自包含输入，含旧候选、待补证项、重复旧 ID、来源和证据；不需要外部 curation 或修订文件。
- **C03 维护**：一个自包含输入，含现有库、明确 `change_requests`、术语/来源合并及预期 outcome。本包 C03 是自建执行器夹具，不冒充独立 Agent 维护实验。

## 期望产出

- 每个案例生成 `terms.json`、`pending.json`、`sources.json`、`evidence.json`、`changes.json`、`run-log.json`、`summary.md` 和机器可读 `result.json`。
- collected 条目具有稳定 ID、中英文名、定义、使用边界和可回查证据；缺证概念进入 pending，并说明检索范围、缺证原因与下一步。`changes.json` 保留合并、维护及修订前后值，`run-log.json` 绑定输入、curation 和修订文件哈希。
- 成功判据是构建与独立 QA 均 0 错误、关联和原文短引核验通过、候选/来源数量守恒；pending 警告表示学术工作尚未完成，不被伪装成全部收录。

## 不处理情况

- 不在离线复跑中宣称联网检索，不自动发现文献、编造翻译/引文或用答案表凑数；脚本保留 Agent 已完成的语义判断，而非代替文献理解。
- 不把局部阅读说成全文核验，不把结构 QA 当作领域专家审稿，不把同 DOI 多入口算成独立支持。
- 没有本体定义和映射证据时不强行收录 ontology identifier；没有公平 A/B 时不声称质量、效率或稳定性提升。

## 价值

- 把“来源 → 独立语义整理 → 首轮 raw → 人工/Agent 复核 → 哈希绑定修订 → final → 独立 QA”固化为可复跑链，能定位名称过宽、阈值外推、重复入口和悬空证据等具体失败。
- 稳定 ID、pending 和逐字段 old/new 记录降低后续维护中的覆盖丢失与静默改写风险；标准库实现和冻结短摘录使离线复验成本低、依赖少。

# 好作品 — Self-check and limitations

## 脚本与资源分工

- `scripts/terminology.py`：组合 source-only 输入与 Agent curation，执行合并和显式修订，生成七件账本及 `result.json`，并调用 QA；不负责自动文献理解。
- `scripts/qa.py`：独立重算输入/中间稿/修订哈希，检查精确短引、证据关联、pending、合并目标、数量守恒和 run-log；发现篡改或断链即失败闭合。
- `input.json` 与 `cases/C01/input.json`、`cases/C03/input.json`：冻结任务、来源和夹具操作；根 C02 输入不含答案。curation 只保存首轮语义中间稿，`revision-requests.json` 只保存 raw 后修订，二者职责不混合。
- `references/schema.md`、`references/evidence-rules.md`：字段和证据判定约束；`examples/smoke-*` 只验证空目录安装运行，不计入正式成果。

## 执行步骤

1. 冻结输入并生成/更新 curation 的 input 哈希；先运行不带修订参数的 C02，保留真实 `raw-output/`。
2. 阅读 raw terms、changes、run-log 和 summary，逐项回对短引；仅在复核后创建/重绑 `revision-requests.json` 的 input、curation、raw terms、raw changes、raw run-log 五个哈希。
3. 带 `--revision-requests` 生成 final，再用 `scripts/qa.py` 独立核验；分别运行 C01/C03 及各自 QA。
4. 运行扩展自测、当前 trace 的官方 CLI 校验和 shared preflight 空目录只读冒烟；将真实错误数、事件数、文件数和字节数写回本页及验证记录。

## 判断规则

- **收录**：名称、定义和边界必须能回到具体 excerpt/locator；定义是来源支持的改写，精确短引不可改写。证据不足时保留 pending，不从相邻概念推断。
- **合并**：术语合并保留旧 ID 和证据；同 DOI 的来源入口合并并保留 alias，不增加独立文献数。
- **修订**：只在 raw 之后提出；每个字段的 old_value 必须等于当前 raw，新值必须等于 final，五哈希不一致即拒绝执行。
- **通过**：构建、独立 QA、扩展自测与 preflight 分别记录，不能以一种结构检查替代另一种检查或外部语义审核。

## 新案例复用

- **新 C02**：替换领域、主题和真实来源短摘录，保持公开输入 source-only；Agent 另写新 curation，依次执行 raw、复核、修订请求、final 和 QA，不复用本例哈希或结论。
- **新 C01**：把旧表行、重复关系和证据放入自包含输入，运行 `terminology.py --input <case.json> --output <dir>`，再让 `qa.py` 检查合并和候选守恒。
- **新 C03**：提供稳定目标 ID、明确的 change request/outcome 和必要证据；预置操作只验证执行器。若要证明独立维护能力，必须另做真实阅读与决策记录。
- 新案例沿用相同七件产物和 QA 契约；先跑代表性样例，再扩展条目。遇到缺证、访问失败或概念不符，输出 pending/限制，而不是降低证据规则。

## 实际交付与结果

- 正式 C02：6 条 collected、1 条 pending、5 篇独立文献、21 条证据、10 条变化记录。
- C01：4 条 collected、1 条 pending、4 篇独立来源、14 条证据、1 个重复旧 ID 合并。
- C03 自建软件夹具：6 条 collected、1 条 pending、5 篇独立来源、21 条证据、6 项预置 outcome 的请求、1 个术语合并和 1 个来源入口合并；只验证执行器，不证明独立 Agent 维护能力。
- C02 公开 `input.json` 真正 source-only；生成器不预置候选/答案/证据关联/修订。Agent实际阅读22条短摘录后独立写 `curation.json`（无revisions），过程见 `work/agent-curation-session.md`。
- `raw-output/` 是首次Agent建表的实际未修订输出，无skip标志；raw复核后才形成独立 `revision-requests.json`，绑定input/curation/raw哈希，3项修订前后值保存在根 `changes.json`。
- 所有七件产物由 `scripts/terminology.py` 实际执行生成；QA 报告和轨迹保存在任务 `work/`，不属于 Skill 安装包。

# 好效果 — Verification and limits

## 最终检查数字

- 自测：`32` 项通过，`0` 项失败。
- Shared preflight：文件数 `50`，总字节 `339159`，错误 `0`，警告 `0`。
- 冒烟：通过（Linux/WSL，只读包、空工作目录，`result.json` 含有效 `outputs`）。
- Trace：本地 JSONL 验证通过（20 条记录、7 个公共构建/QA命令）；WSL 官方 `playground trace validate` 返回 `valid=true`、`jsonl_events=20`、`usable_events=20`。

## 限制

1. `cell type ontology identifier / 细胞类型本体标识符` 缺少本体定义与映射证据，保留 pending/missing；结构 QA 通过不表示学术任务全部完成。
2. Haghverdi 论文只实际读取摘要、元数据和参考列表；其他全文来源也只读已记录的相关章节，不声称逐字阅读全文。
3. 中文名区分直接中文用法和整理者翻译；定义是来源支持的改写。结构 QA 不替代领域专家语义复核。
4. C01/C03 是明确标注的自建审核/维护夹具，不冒充主办方未获得的固定输入；C03输入的 outcome/merges 只证明执行器行为。正式真实积累是根 C02。
5. 无公平 A/B，不声称质量、效率或稳定性增益。无官方分数；未执行 Git、匿名公开链接验证、dry-run 或平台提交（用户明确禁止 Git 和平台提交）。
