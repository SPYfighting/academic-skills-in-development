# CHANGELOG

## evidence-bound-bilingual-terminology-v1.3.0 — 2026-12-13

### Changed — SCTI-T007 evidence completion only

- 先更正真实提交记录：v3 attempt `159605` / job `129766` = **84 final**，较 v2=81 **+3**，成为当前冠军；v1=80，配额 3/5。v4 从完整保留的 v3 分支，未 Git、未发布、未平台提交。
- 唯一变量只处理原 `SCTI-T007` pending 缺口。实际使用 paper_search/web_search/web_fetch 并读取保存文本，新增 [CellOntologyMapper 原始论文](https://doi.org/10.1002/imo2.70064)及期刊官方中文配套材料、[The Cell Ontology in the age of single-cell omics 权威综述](https://doi.org/10.1038/s41597-026-07173-8)。前者直接支持名称到本体标识符的映射，后者支持无歧义/稳定标识符和 `CL:0002063` 实例。
- T007 规范为“细胞本体标识符 / Cell Ontology identifier”，定义、边界、别名、5 条证据、短引、locator 与阅读范围均落账，转为 collected。中文完整规范名未在已读中文来源中逐字出现，故诚实标为 `working_translation` / 工作译名；E007B 仅为 `zh_context`，没有伪造 `zh_name`。
- C02 final 为 **7 collected / 0 pending、11 独立来源、30 证据、34 changes**。前六项及六份直接中文名称证据逐值不变；C01/C03 输入、核心输出和六项历史维护决策不变，历史 pending 不被新根库证据静默改写。
- 公开 C02 `input.json`、首轮 `curation.json` 和全部 `raw-output/` 与 v3 逐字节相同；v4 的 2 个来源、5 条证据及 T007 状态修订只追加到原五哈希绑定的 post-raw 请求，由脚本 1.3.0 实际构建 final，`changes.json` 保留 pending→collected 等前后值。
- 聚焦 QA、20 项自测、C01/C03 raw/final 回归、23/23 官方 trace validate 和 shared preflight `--smoke` 的最终数字见 `SUBMISSION.md`、`work/v4-验证记录.md`。未做公平 A/B，不声称分数或质量/效率/稳定性增益。

## evidence-bound-bilingual-terminology-v1.2.0 — 2026-12-13

### Changed — independent Chinese-name evidence

- 从完整保留的 v2 复制 v3；唯一变量是六个现有 collected 规范中文名的独立中文文献证据，不增术语、不改中文名、定义、边界或 C03 维护决策。用户给定基线为 v2 attempt `159328`=81、v1=80，v2 commit `63337de2ce2452c374f43e68d104814ccaa6d0f1`；本轮不重新评分。
- 实际使用 paper_search/web_search/web_fetch 并读取保存文本。批次效应、数据整合复用并复核潘多综述；整合锚点、细胞聚类、标记基因、细胞类型注释分别新增真实 DOI `10.12289/j.issn.2097-4345.24290`、`10.15888/j.cnki.csa.009638`、`10.16571/j.cnki.1008-8199.2020.07.008`、`10.12113/202402008`。
- 六项均标 `direct_chinese_usage`，无工作译名；每项有精确短引、locator 和实际阅读范围。新增证据只支持 `zh_name`，不冒充定义/边界证据。潘多的“锚点”改标 `zh_alias`，“细胞聚类在一起”改标 `zh_context`，完整规范名由新论文支持。
- C02 保持 6 collected/1 pending，final 为 9 个独立来源、25 条证据、26 条变化。新增来源/证据和名称状态均置于原哈希绑定的 post-raw `revision-requests.json`，由脚本实际构建 final；公开 input、首轮 curation 和 raw 不改写。
- QA 新增 `direct_chinese_usage` 必须有完整规范中文名的精确 `zh_name` 短引，工作译名必须显式标记；脚本版本 1.2.0。C03 raw/final 与 C01 核心输出回归通过，T007 继续 pending/missing。
- 聚焦验证的最终数字见 `SUBMISSION.md` 和 `work/v3-验证记录.md`。未做公平 A/B，不声称分数或质量/效率/稳定性增益；未 Git、未公开发布、未平台提交。

## evidence-bound-bilingual-terminology-v1.1.0 — 2026-12-13

### Changed — C03 independent maintenance chain

- 从完整保留的 v1 复制 v2；唯一变量是 C03 维护真实性。公开 C03 输入不再含预写 `outcome`、`merges`、`source_merges`、`revisions`，旧 candidates/evidence/sources 与 v1 逐值一致。
- Agent 实际阅读旧表、来源、短引和证据后独立写 `work/C03-maintenance/maintenance-curation.json`；首次 raw 为 15 changes、无 revisions，raw 阅读后形成 1 项别名修订，final 为 16 changes 并保留 old/new。
- QA 新增 request-only 输入、独立 maintenance curation、旧表不可替换、raw stage/无修订状态及五哈希绑定检查；脚本版本为 1.1.0。
- C03 过程文件留在任务工作区，包内替换旧输入/final而不增加重复夹具；C02 的 6 collected/1 pending、5 个独立 DOI、21 条证据与引文保持不变，C01 输入不变。
- 聚焦验证：C03 raw/final、C01/C02 构建和独立 QA 均 0 错误；20 项自测通过。未做 A/B，不声称分数或质量/效率增益；未 Git、未平台提交。

## evidence-bound-bilingual-terminology-v1.0.0 — 2026-12-12

### Added

- C01/C02/C03 统一标准库 CLI，以及独立 fail-closed QA。
- 单细胞转录组整合与细胞类型注释真实库：6 条 collected、1 条 pending、5 个独立来源、21 条证据。
- C02 原始输出、3 项语义修订、C01 自建旧表审核和 C03 六项维护请求。
- 稳定 ID、待补证状态、DOI 关联、精确短引、重复术语/同 DOI 入口合并、变化守恒、运行日志和冒烟结果。
- 双安装路径、公开 schema/证据规则、MIT LICENSE 和 NOTICE。

### Fixed — 2026-12-13 audit-chain repair

- `prepare_inputs_v1.py` 不再含完整 CANDIDATES/EVIDENCE/REVISIONS，也不生成Agent curation；公开输入真正source-only。
- Agent实际阅读公开来源卡后独立写revision-free `curation.json`；首次raw运行之后才复核并另写哈希绑定的 `revision-requests.json`，移除 `--skip-revisions` 伪链入口。
- C03明确降级为自建软件执行器夹具声明；PMC别名的 `url`/`reading_url` 与changes旧值统一为真实PMC入口。
- 自测扩展为30项，新增raw顺序、哈希绑定、旧值/新值、C03入口和skip拒绝测试。

### Fixed — 2026-12-13 second-round metadata and submission repair

- 依据 PubMed 34713670 / NCBI ESummary，将 DOI `10.7507/1001-5515.202104073` 的期刊统一更正为《生物医学工程学杂志》/ *Journal of Biomedical Engineering*；同步生成器、根 input、raw/final sources 和 C01/C03 输入输出。
- 按真实顺序重建 raw、复核并重绑五个 chain 哈希，再生成 final；raw terms/changes 内容未变，其旧哈希经重算保持不变，raw run-log 等新哈希按实际运行写入。
- `SUBMISSION.md` 补全典型输入、期望产出、不处理情况和价值，并集中说明脚本资源分工、执行步骤、判断规则与新案例复用。
- 自测扩展为32项，新增所有公开来源快照的期刊一致性和 SUBMISSION 内容检查。

### Validation

- 公共 C01/C02/C03 构建和独立 QA：实际执行，0 错误。
- 自测与 shared preflight 的最终数字见 `SUBMISSION.md`；工作区保留完整报告。
- 未进行公平 A/B，因此没有质量、效率或稳定性增益结论。
- 未执行 Git、公开发布或平台提交；没有官方 attempt、分数或匿名 URL 可访问性结论。
