# Evidence-bound bilingual terminology

中文 English 双语术语库 Skill：`evidence-bound-bilingual-terminology`。目标是把旧表审核、新表建设和持续维护落实为可复跑、可审计的证据账本，而不是用预置中英对照答案凑满表格。

## 已实现的公开成果

- 领域：**单细胞转录组数据整合与细胞类型注释**。
- C02 正式库：**6 条 collected、1 条 pending、9 篇独立文献、25 条证据记录、26 条变化记录**。v3 唯一变量是中文等价名称证据：6/6 规范中文名均有实际读取的直接中文用法，新增 4 个真实 DOI 和 4 条 `zh_name` 证据；未增删术语或改中文名、定义、边界。
- C01 自建旧表审核：4 条 collected、1 条 pending、1 个重复旧行合并。
- C03 真实维护链：6 条 collected、1 条 pending、5 篇独立文献、21 条证据；6 项原始请求、1 个术语合并、1 个同 DOI 来源入口合并。公开输入不含最终 outcome/merges/revisions，Agent 实际阅读后独立形成 maintenance curation。
- C02 `raw-output/` 是首次实际运行 revision-free Agent `curation.json` 的未修订输出，不是 `--skip-revisions` 模拟；复核raw后才另建 `revision-requests.json`，v1/v2 的3项语义修订及前后值均保留。v3 在同一哈希绑定 post-raw 请求中增加 4 个来源、4 条证据、2 项证据支持范围修正及 6 项中文名状态修订，由构建器实际生成 final。
- C03 首次 raw 为 15 条变化、无 revisions；raw 阅读后形成 1 项别名修订，final 为 16 条变化并保存 old/new。过程快照保存在任务 `work/C03-maintenance/`，实际阅读顺序见 `work/agent-maintenance-session.md`。
- C03 raw/final 与 C01/C02 回归的构建和独立 QA 均为 0 错误；pending 和局部阅读仍是明确限制，不是错误。

## 真实来源

1. Haghverdi et al. (2018), [Batch effects in single-cell RNA-sequencing data are corrected by matching mutual nearest neighbors](https://doi.org/10.1038/nbt.4091)。实际读取出版商摘要、元数据和参考列表；未声称阅读全文。
2. Stuart et al. (2019), [Comprehensive integration of single-cell data](https://doi.org/10.1016/j.cell.2019.05.031)。实际读取 Abstract、Introduction、锚点相关 Results 和 STAR Methods 的相关小节。
3. Kiselev et al. (2017), [SC3: consensus clustering of single-cell RNA-seq data](https://doi.org/10.1038/nmeth.4236)。实际读取 Abstract 及聚类、差异表达、标记基因相关 Methods。
4. Aran et al. (2019), [Reference-based analysis of lung single-cell sequencing reveals a transitional profibrotic macrophage](https://doi.org/10.1038/s41590-018-0276-y)。实际读取 Abstract、参考注释 Results、Discussion 限制和 SingleR Online Methods。
5. 潘多等 (2021), [单细胞数据的整合方法综述](https://doi.org/10.7507/1001-5515.202104073)，《生物医学工程学杂志》/ *Journal of Biomedical Engineering*（PubMed 34713670）。用于“批次效应”“数据整合”的直接中文用法、整合输出类型和“锚点”别名语境；它是权威综述，不冒充方法首创论文，也不用于代替其他规范名的证据。
6. 李春雨等 (2025), [基于免疫细胞微环境分析不同心肌病的异质性](https://doi.org/10.12289/j.issn.2097-4345.24290)，《同济大学学报（医学版）》。实际读取期刊 HTML 相关正文及其他记录章节；§1.3 直接使用“整合锚点”。
7. 蒋维康、王劲贤 (2024), [联合对比学习与图神经网络的自优化单细胞聚类](https://doi.org/10.15888/j.cnki.csa.009638)，《计算机系统应用》。实际读取官方目次完整中文摘要和 DOI 元数据；摘要直接使用“细胞聚类”，未声称阅读全文。
8. 许涛等 (2020), [基于单细胞测序分析三阴性乳腺癌中巨噬细胞标记基因及其功能](https://doi.org/10.16571/j.cnki.1008-8199.2020.07.008)，《医学研究生学报》。实际读取国家学术搜索完整中文摘要、引用信息和 DOI 元数据；直接使用“标记基因”，未声称阅读全文。
9. 袁佳欣、刘宏德 (2025), [scTransformer:一种基于深度学习的单细胞类型识别方法](https://doi.org/10.12113/202402008)，《生物信息学》。实际读取 DOI 落地页中英文题录、摘要和关键词；直接使用“细胞类型注释”，未声称阅读全文。

六项逐条短引、locator 和阅读范围另汇总于任务工作区 `work/中文证据摘要.md`；包内以 `sources.json` 和 `evidence.json` 为准。

每条证据的短引、具体 locator 和实际阅读范围见根目录 `evidence.json` 与 `sources.json`。公开 C02 `input.json` 只含领域、概念主题和真实文献材料，**不含候选、答案、定义、证据关联或修订计划**；`work/prepare_inputs_v1.py` 也不生成这些语义内容。Agent 实际阅读22条公开短摘录后独立写入 `curation.json`，该文件始终不含最终 revisions。复跑不联网，仅使用冻结快照；真实阅读和raw复核顺序见任务 `work/agent-curation-session.md`。

## 安装与快速开始

依赖仅为 Python 3 标准库。安装到 `/skills/weekly-skill`；评测兼容路径为 `/app/submission`。本地也可直接在本目录运行。

```bash
if [ -d /skills/weekly-skill ]; then SKILL_DIR=/skills/weekly-skill; else SKILL_DIR=/app/submission; fi
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/input.json --curation /input/curation.json --revision-requests /input/revision-requests.json --output /app/output
python3 "$SKILL_DIR/scripts/qa.py" --case-dir /app/output --input /input/input.json --curation /input/curation.json --revision-requests /input/revision-requests.json --json /app/work/qa.json
```

C02 首次建表、真实raw复核、再应用独立修订请求（两步之间必须由Agent阅读raw并创建修订文件）：

```bash
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/input.json --curation /input/curation.json --output /app/work/raw-output
# Agent reviews raw-output and writes /input/revision-requests.json with raw hashes.
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/input.json --curation /input/curation.json --revision-requests /input/revision-requests.json --output /app/output
```

C01 只需把 `--input` 换为对应冻结输入，不需要外部 curation。C03 使用请求型公开输入，必须按相同“raw → 阅读复核 → revisions → final”顺序提供独立 maintenance curation：

```bash
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/C03-input.json --curation /input/maintenance-curation.json --output /app/work/C03-raw
# Agent reviews C03-raw; only then writes hash-bound maintenance-revisions.json.
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/C03-input.json --curation /input/maintenance-curation.json --revision-requests /input/maintenance-revisions.json --output /app/output
```

`result.json` 用于本地和冒烟检查，不是平台成绩。

## 目录

```text
SKILL.md
input.json                  来源型公开任务，无答案表
curation.json               独立Agent首轮语义中间稿，不含revisions
revision-requests.json      raw复核后形成，绑定input/curation/raw哈希
terms.json / pending.json / sources.json / evidence.json
changes.json / run-log.json / summary.md / result.json
raw-output/                 首次Agent建表的实际未修订输出（无skip标志）
cases/C01/input.json
cases/C01/output/           C01 七件产物与 result
cases/C03/input.json        旧表/来源/证据与无答案维护请求
cases/C03/output/           C03 final 七件产物与 result
work/C03-maintenance/       任务工作区中的独立决策、raw、raw后修订与QA（不占包文件数）
examples/smoke-input.json   单条安装测试，不是成果库
examples/smoke-curation.json
scripts/terminology.py
scripts/qa.py
references/schema.md
references/evidence-rules.md
```

## 语义与许可边界

- 代码负责保留 Agent 已完成的文献阅读和语义判断，不假装自动完成文献理解。
- 中文名称逐项标为 `direct_chinese_usage` 或“工作译名”；直接用法要求完整规范名出现在实际读取的中文短引中，不能只凭英文概念或别名推断。定义仍是来源支持的改写，不是引号内原文。
- 同一论文多个入口按 DOI 合并，不增加独立来源数。
- 未读、访问失败、概念不符或缺证候选保留 pending；本库的 cell type ontology identifier 即为 pending/missing。
- 没有同输入、同模型、同工具、同预算的公平 A/B，不声称质量、效率或稳定性提升。
- 论文全文版权归相应权利人；本包只保存核验所需短引。代码与原创文档许可见 `LICENSE`，参考与改动范围见 `NOTICE.md`。

## GitHub 状态

`GITHUB_URL.txt` 按指定 slug 与 tag `evidence-bound-bilingual-terminology-v1.2.0` 写入不可变目标 URL。本次仅完成本地包，**未执行 Git、未推送、未做匿名公开链接验证、未向平台提交**，因此该 URL 目前不是已验证的公开发布地址，也没有 v3 官方分数；用户给定 v2 attempt 159328 为 81、v1 为 80，本轮不重新评分。
