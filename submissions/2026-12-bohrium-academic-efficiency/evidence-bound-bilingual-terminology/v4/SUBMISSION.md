# 好任务 — Skill identity

- Slug：`evidence-bound-bilingual-terminology`
- Tag：`evidence-bound-bilingual-terminology-v1.3.0`
- Domain：单细胞转录组数据整合与细胞类型注释
- Run：`python3 scripts/terminology.py --input <frozen-input.json> --curation <revision-free-agent-curation.json> --revision-requests <post-raw-revision-requests.json> --output <output-dir>`，再用 `scripts/qa.py` 带同样输入独立核验。C01 无需外部 curation；C02/C03 均先 raw、后复核修订，C03 使用独立 maintenance curation。安装后的完整命令见 `SKILL.md`。
- Entry：`SKILL.md`；`scripts/terminology.py`；`scripts/qa.py`。
- Dependencies：Python 3 standard library only；replay 无网络依赖。
- GITHUB_URL：根文件第一行记录指定 tag 的不可变目标 URL；本地交付未推送，URL 尚未公开验证。

## 典型输入

- **C02 新建库**：声明研究子领域、目标收录数和概念主题；提供带来源卡、DOI、实际阅读范围及短摘录的 source-only `input.json`。本例为 5 篇文献、22 条短摘录、7 个主题。Agent 阅读后另写不含 revisions 的 `curation.json`，先产出 `raw-output/`，复核后才写绑定哈希的 `revision-requests.json`。
- **C01 旧表审核**：一个自包含输入，含旧候选、待补证项、重复旧 ID、来源和证据；不需要外部 curation 或修订文件。
- **C03 维护**：公开输入含不可变旧表、来源、证据和 6 项原始 `change_requests`，但不含最终 outcome、merges、source_merges 或 revisions。Agent 阅读后独立写 `maintenance-curation.json`，先跑 raw，再根据 raw 复核另写哈希绑定修订。旧表和请求为自建流程材料，维护决策与运行链是本次 Agent 实际形成的记录。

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
- `input.json` 与 `cases/C01/input.json`、`cases/C03/input.json`：冻结任务和来源；根 C02 不含答案，C03 只含旧表/证据/原始请求。根 `curation.json` 与任务工作区 `work/C03-maintenance/maintenance-curation.json` 只保存各自首轮语义决策；外部 revision 文件只保存 raw 后修订，二者职责不混合。
- `references/schema.md`、`references/evidence-rules.md`：字段和证据判定约束；`examples/smoke-*` 只验证空目录安装运行，不计入正式成果。

## 执行步骤

1. 冻结输入并生成/更新 curation 的 input 哈希；C02 由 Agent 从来源独立建表，C03 由 Agent 阅读旧表/请求/证据后独立形成维护决策。两者首轮 curation 都不含 revisions。
2. 先运行不带修订参数的 C02/C03，保留真实 raw；阅读 raw terms、changes、run-log 和 summary，逐项回对短引，仅在复核后创建 input、curation、raw terms、raw changes、raw run-log 五哈希绑定的修订文件。
3. 带 `--revision-requests` 生成 final，再用 `scripts/qa.py` 独立核验；回归 C01/C02 并分别检查 raw/final 的变化守恒。
4. 运行聚焦自测、当前 trace 的官方 CLI 校验和 shared preflight 空目录只读冒烟；将真实错误数、事件数、文件数和字节数写回本页及验证记录。

## 判断规则

- **收录**：名称、定义和边界必须能回到具体 excerpt/locator；定义是来源支持的改写，精确短引不可改写。证据不足时保留 pending，不从相邻概念推断。
- **合并**：术语合并保留旧 ID 和证据；同 DOI 的来源入口合并并保留 alias，不增加独立文献数。
- **修订**：只在 raw 之后提出；每个字段的 old_value 必须等于链上当前修订前状态，新值必须等于 final，五哈希不一致即拒绝执行。证据补充使用同一哈希绑定请求，不改写公开输入、首轮 curation 或 raw。
- **通过**：构建、独立 QA、扩展自测与 preflight 分别记录，不能以一种结构检查替代另一种检查或外部语义审核。

## 新案例复用

- **新 C02**：替换领域、主题和真实来源短摘录，保持公开输入 source-only；Agent 另写新 curation，依次执行 raw、复核、修订请求、final 和 QA，不复用本例哈希或结论。
- **新 C01**：把旧表行、重复关系和证据放入自包含输入，运行 `terminology.py --input <case.json> --output <dir>`，再让 `qa.py` 检查合并和候选守恒。
- **新 C03**：公开输入只冻结旧表、证据和原始请求，不写 outcome/merges/revisions；Agent 实际阅读后另写 maintenance curation，依次执行 raw、raw 复核、哈希绑定修订、final 和 QA。不得把事后答案回填公开输入，也不得以脚本执行替代独立维护决策。
- 新案例沿用相同七件产物和 QA 契约；先跑代表性样例，再扩展条目。遇到缺证、访问失败或概念不符，输出 pending/限制，而不是降低证据规则。

## 实际交付与结果

- 正式 C02：**7 条 collected、0 条 pending、11 篇独立文献、30 条证据、34 条变化记录**。前六项规范中文名继续为 `direct_chinese_usage` 且逐值不变；v4 只补 T007，新增 [10.1002/imo2.70064](https://doi.org/10.1002/imo2.70064) 与 [10.1038/s41597-026-07173-8](https://doi.org/10.1038/s41597-026-07173-8) 两个 DOI、5 条证据。T007 为“细胞本体标识符 / Cell Ontology identifier”，中文名是明确标记的工作译名。真实检索与阅读范围见 `work/v4-检索摘要.md`。
- C01：4 条 collected、1 条 pending、4 篇独立来源、14 条证据、1 个重复旧 ID 合并。
- C03 真实维护链：6 条 collected、1 条 pending、5 篇独立来源、21 条证据、6 项无答案原始请求、1 个术语合并和 1 个来源入口合并；独立 maintenance curation 先落盘，raw 15 条变化，raw 后 1 项别名修订，final 16 条变化。
- C02 公开 `input.json` 真正 source-only；生成器不预置候选/答案/证据关联/修订。Agent实际阅读22条短摘录后独立写 `curation.json`（无revisions），过程见 `work/agent-curation-session.md`。
- `raw-output/` 是首次Agent建表的实际未修订输出，无skip标志；raw复核后才形成独立 `revision-requests.json`，绑定input/curation/raw哈希。v1/v2 的3项语义修订继续保留；v3 在同一 post-raw 请求中追加4个来源、4条证据、2项证据支持范围修正和6项名称状态修订；v4 继续追加 T007 的2个来源、5条证据及1项状态/名称/定义/边界修订。所有前后值保存在根 `changes.json`，公开输入、首轮 curation 与 raw 逐字节不变，由脚本实际生成 final。
- C03 公开输入 SHA-256 为 `830abe4701fea710c26cd3f8c8f1b0a0ee27a7f371760f2ffef3fa4582a7dc81`；独立 curation、首次 raw、raw 后修订及 QA 在 `work/C03-maintenance/`，逐来源判断和实际顺序在 `work/agent-maintenance-session.md`。
- 所有七件产物由 `scripts/terminology.py` 实际执行生成；QA 报告和轨迹保存在任务 `work/`，不属于 Skill 安装包。

# 好效果 — Verification and limits

## 最终检查数字

- 自测：`20` 项通过，`0` 项失败。
- Shared preflight：文件数 `50`，总字节 `430158`，错误 `0`，警告 `0`。
- 冒烟：通过（Linux/WSL，只读包、空工作目录，`result.json` 含有效 `outputs`）。
- Trace：本地 JSONL 验证通过（23 条记录、8 个公共构建/QA命令）；WSL 官方 `playground trace validate` 返回 `valid=true`、`jsonl_events=23`、`usable_events=23`。

## 限制

1. 根 C02 的 `SCTI-T007` 已获得定义、真实映射与 `CL:0002063` 实例证据并转 collected；中文名“细胞本体标识符”没有完整中文名直接用法，仍是明确标记的工作译名。C01/C03 保留各自历史输入和 pending 决策，0 pending 不等于领域全覆盖或专家审核完成。
2. Haghverdi 论文只实际读取摘要、元数据和参考列表；其他全文来源也只读已记录的相关章节，不声称逐字阅读全文。
3. 前六个规范中文名均有直接中文用法，但只证明所录中文名称的实际出现；T007 中文名为工作译名。新增英文摘要证据来自同名作者预印本索引，CellOntologyMapper 的 Wiley 全文受安全验证阻挡；中文官方配套 PDF 和 Tan 综述仅按所记章节阅读。摘要与正文范围分别记录，结构 QA 不替代领域专家语义复核。
4. C01/C03 的旧表和请求是明确标注的自建流程材料，不冒充主办方未获得的固定输入；C03 的独立维护决策、raw 和 raw 后修订已真实落盘，但脚本仍不自动完成文献理解。正式真实积累是根 C02。
5. 无公平 A/B，不声称质量、效率或稳定性增益。v4 无官方分数；未执行 Git、匿名公开链接验证、dry-run 或平台提交（用户明确禁止 Git 和平台提交）。真实既有成绩为 v3 attempt `159605`=84 final（当前冠军，较 v2 +3）、v2 attempt `159328`=81、v1=80，配额 3/5。
