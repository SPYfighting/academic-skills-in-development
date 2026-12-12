# v1 验证记录

## 1. 真实source-only冻结与Agent建表顺序

- 包：`outputs/v1/submission/`；slug `evidence-bound-bilingual-terminology`；目标 tag `evidence-bound-bilingual-terminology-v1.0.0`。本轮仅本地修改和验证，未Git、未dry-run、未提交。
- `work/prepare_inputs_v1.py` 已重建：只写根公开 `input.json` 和 smoke source-only输入，不再含完整 `CANDIDATES`、`EVIDENCE`、`REVISIONS`，不生成/覆盖curation，也不生成C01/C03夹具。
- 根公开输入只有领域、主题、5张来源卡和22条短摘录；无候选、答案、定义、证据关联、merges或修订计划。第二轮期刊名修复后SHA-256：`9b65ce9d210bd4ad9ef9a880bc2ddaed037ad8d9bc22b86a3060f4a46b0eb416`。
- 委派Agent实际用 `read` 阅读所有来源卡/短摘录后，独立写 `curation.json`；语义选择和逐来源判断见 `work/agent-curation-session.md`。本轮仅重绑input哈希后的curation SHA-256：`086fff7b7e92dd9a8b75c44cf0c3f327fab66fee28b1da4ef68d70a026dcb1d5`，无 `revisions`，raw/final使用同一文件。

### 第二轮期刊元数据修复

- NCBI ESummary（PubMed 34713670）将该DOI的 `fulljournalname` 记录为 *Journal of biomedical engineering*，据此将旧值“生物化学与生物物理进展 / Progress in Biochemistry and Biophysics”更正为“《生物医学工程学杂志》/ Journal of Biomedical Engineering”（[10.7507/1001-5515.202104073](https://doi.org/10.7507/1001-5515.202104073)）。
- 同步修改 `work/prepare_inputs_v1.py`、根公开 `input.json`、C01/C03输入；随后实际重跑raw/final/C01/C03，因此 `raw-output/sources.json`、根 `sources.json`、C01/C03输出 `sources.json` 均由执行器重新生成，不是只改根展示文件。
- 重跑顺序为 corrected input → rebound curation → revision-free raw → raw阅读复核 → 重绑五哈希的 revision-requests → final/独立QA。当前 `revision-requests.json` SHA-256：`7ccd2552d6fc30ec83321ba9f1af7c78fd4fc813706498c06998a36beab2cdd1`，与final run-log一致。

## 2. 首次raw、真实复核、独立修订请求

首次实际命令（工作目录 `outputs/v1/submission`）：

```powershell
python scripts/terminology.py --input input.json --curation curation.json --output raw-output
```

- 实际输出：6 collected、1 pending、5独立来源、21证据、7变化；QA 0错误、1个pending警告。
- `raw-output/run-log.json`：`run_stage=first_agent_build_before_revision_review`、`revision_requests_sha256=null`、`revisions_applied=false`，命令没有 `--skip-revisions`。
- `raw-output/changes.json`：`revision_policy=none_declared_initial_build`。这是首次Agent建表运行的未修订输出，不是预置最终revisions再skip的模拟。
- 第二轮raw绑定哈希：terms `bb7cc5ab5f43a710a9c4035e072937c574030b9220193486fe0dd7dd05d65a4a`；changes `c1ca3d5effd1aaecfad0f68ddf87cdbf08f3af4aa522e8c01186da5df3ced366`；run-log `0f0683e653fe52037bb0d28a753597d0c09a239a7a084d427934ceb0a8b5bb1d`。前两项因内容未变，重算哈希与上一轮相同；run-log因绑定和时间戳变化而更新。
- Agent随后实际读取raw terms/changes/run-log/summary，发现T003锚点泛化、T005阈值/稳定性外推、T006名称过宽，才创建根 `revision-requests.json`。该文件记录上述五个输入/curation/raw哈希和3项请求；执行器及QA会重算并失败闭合。

最终实际命令：

```powershell
python scripts/terminology.py --input input.json --curation curation.json --revision-requests revision-requests.json --output .
```

最终6 collected、1 pending、5独立来源、21证据、10变化；3个revise记录逐字段保存raw旧值和最终新值，QA 0错误。代码已删除 `--skip-revisions` 入口，自测验证传入它会失败。

## 3. C01/C02/C03实际公共运行与独立QA

最终执行：

```powershell
python work/run_public_v1.py --stage final --fresh-trace
```

Runner分 `initial`/`final` 两阶段，不会自动替Agent生成修订请求。本轮最终trace从已保存的真实raw run-log恢复首轮命令证据，明确标为“实际先前执行、非本次重跑”，随后实际执行最终C02、C02 QA、C01、C01 QA、C03、C03 QA六个命令；合计7个公共构建/QA命令，全部0错误。

| 环节 | collected | pending | 独立来源 | 证据 | changes | 合并/守恒 |
|---|---:|---:|---:|---:|---:|---|
| C02 首次raw | 6 | 1 | 5 | 21 | 7 | 7候选守恒；无revisions；无skip |
| C02 最终 | 6 | 1 | 5 | 21 | 10 | 7候选守恒；3项raw后修订 |
| C01 自建审核夹具 | 4 | 1 | 4 | 14 | 7 | 6输入候选 = 4 + 1 + 1 merged old ID |
| C03 自建执行器夹具 | 6 | 1 | 5 | 21 | 16 | 8候选 = 6 + 1 + 1；6入口 = 5 + 1；6请求全记录 |

独立报告：`work/qa-C02-v1.json`、`work/qa-C01-v1.json`、`work/qa-C03-v1.json`；汇总：`work/public-run-result-v1.json`。

C03输入、输出run-log/summary和文档均明确：它是**自建软件夹具**，预置 `outcome/merges` 只证明执行器按给定请求落账，不证明独立Agent维护能力。`SRC-STUART-2019-PMC` 的 `url` 与 `reading_url` 均为 `https://pmc.ncbi.nlm.nih.gov/articles/PMC6687398/`；`cases/C03/output/changes.json` 的merge_source旧值也为该PMC URL。C03输入SHA-256：`15ddba2d7c1bf658e892600483240d01593ce04498fd74dd0d59af6f7fdfcd38`；C01输入SHA-256：`303f8ec7286998f958ddc2088f394da37221fa3243cfc59780d24dc9658150f8`。

## 4. 扩展自测

执行 `python work/run_selftest_v1.py`，`work/selftest-v1.json`：**32运行、32通过、0失败**，Windows Python 3.9.13。

覆盖原有关联储备、精确短引、DOI、稳定ID、pending、C01/C03合并、确定性、冒烟和失败闭合，并新增：

1. 生成器无答案/证据/修订常量，公开输入无语义答案字段；
2. curation无revisions，raw无skip且raw/final curation哈希一致；
3. 修订请求绑定input/curation/raw terms/changes/run-log；
4. 每个修改字段的旧值等于raw、新值等于final；
5. C03夹具声明及PMC url/reading_url/changes旧值；
6. 修订请求哈希篡改失败闭合；
7. 已删除的 `--skip-revisions` 路线被CLI拒绝；
8. 生成器、根input、raw/final sources及C01/C03输入输出的目标DOI期刊名全部一致，包内无旧刊名；
9. SUBMISSION包含典型输入、期望产出、不处理情况、价值，以及脚本资源分工、步骤、判断规则和新案例复用。

## 5. Shared preflight与冒烟

在Linux/WSL实际执行：

```bash
python3 bohrium/helpers/preflight_pkg.py \
  "题目/2026-12学术效率-科研写作-专业领域中英术语库建设/outputs/v1/submission" \
  --smoke --json "题目/2026-12学术效率-科研写作-专业领域中英术语库建设/work/preflight-v1.json"
```

最终报告：`ok=true`、0 errors、0 warnings、50 files、339159 bytes。冒烟从空工作目录运行只读包副本，退出码0，`output/result.json` 含有效 `case_id`、`status=success` 和非空 `outputs`。包满足≤50文件限制。

## 6. Trace与官方CLI边界

- 新trace：`work/traces/v1.jsonl`，20条记录，角色仅user/assistant/tool，全部 `reused=false`；含7个公共命令结束码、真实raw证据来源、raw后修订哈希和32项自测成功终止事件。
- `python work/validate_trace_v1.py` 本地结构/时间戳/唯一tool-call/7命令/终止事件验证通过，见 `work/trace-validation-v1.json`。
- 已实际执行 `wsl -d Ubuntu-24.04 -- env PATH=/home/dev/.local/bin:/usr/local/bin:/usr/bin:/bin playground trace validate --trace <当前v1.jsonl>`，返回 `valid=true`、`format=jsonl`、`jsonl_events=20`、`usable_events=20`；本地与官方验证均对应当前trace。

## 7. 调试留痕与限制

- 第一次带外部修订的最终运行在终止二次QA漏传 `revision_requests_path`，出现 `run-log unexpectedly references external revision requests`；检查 `scripts/terminology.py` 后修正第二个 `validate_case` 调用并重跑，最终0错误。raw未被此次调试改写。
- `SCTI-T007 cell type ontology identifier` 仍为pending/missing；没有本体定义或映射证据。
- Haghverdi只读摘要和元数据；其他全文来源只读记录的小节。结构QA不是专家语义审查或全文核验。
- C01/C03不是主办方Wenyon固定输入；Wenyon因无Vouch session未下载。C03不声称独立Agent维护能力。
- 无公平A/B，不声称质量、效率或稳定性增益；本轮没有新增文献、DOI或引文。
- 按用户要求未执行Git、公开推送、匿名URL验证、dry-run或平台提交；无attempt id、官方分数或平台反馈。官方trace validate已在本轮完成。
