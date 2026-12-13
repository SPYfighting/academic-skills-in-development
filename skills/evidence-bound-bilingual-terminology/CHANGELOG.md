# CHANGELOG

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
