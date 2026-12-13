# C03-maintain-single-cell-library-v1 运行摘要

- 模式：C03（C01 旧表审核 / C02 新建 / C03 维护）
- 领域：单细胞转录组数据整合与细胞类型注释 / Single-cell transcriptome data integration and cell type annotation
- 收录术语：6
- 待补证：1
- 独立来源：5
- 证据记录：21
- 变化记录：16
- 结构 QA：0 错误；1 警告

## 实际范围

C03 使用自建旧表与6项原始维护请求验证真实维护链。公开输入不含最终 outcome、merges、source_merges 或 revisions；Agent 阅读旧表、来源卡、短引和证据后独立决策，先保留 raw，再复核修订。它不是主办方固定案例。

本次复跑只读取公开 input.json 及（如有）单独保存的 Agent curation，不联网；C02 公开输入不含中英答案表。此前的在线检索与阅读范围在 sources.json 中逐条记录。摘要证据与正文证据分别标记，局部阅读不称为全文核验。

## 收录条目

- `SCTI-T001`：批次效应 / batch effect；证据 E001A, E001B, E001C。
- `SCTI-T002`：数据整合 / data integration；证据 E002A, E002B, E002C。
- `SCTI-T003`：整合锚点 / integration anchor；证据 E003A, E003B, E003C, E003D。
- `SCTI-T004`：细胞聚类 / cell clustering；证据 E004A, E004B, E004C, E004D。
- `SCTI-T005`：标记基因 / marker gene；证据 E005A, E005B, E005C。
- `SCTI-T006`：细胞类型注释 / cell type annotation；证据 E006A, E006B, E006C, E006D。

## 待补证与限制

- `SCTI-T007`：细胞类型本体标识符 / cell type ontology identifier；missing；已读文献支持细胞类型注释，但没有提供细胞类型本体标识符的定义、标识映射或它与标签迁移的边界；不能从 annotation 推断 ontology identifier。
- 中文规范名逐项区分 direct_chinese_usage 与工作译名；直接用法只证明中文名称，不自动证明定义、边界或译名偏好已获专家共识。
- 本流程执行结构、关联、原文短引和记录守恒检查，不替代专家对定义和中英概念对应的语义审查。
- 本次没有公平 A/B 对照，不声称质量、效率或稳定性增益。

## 修订链

../../../../../work/C03-maintenance/raw-output 是首次 Agent 运行的未修订输出；复核后形成的独立修订请求已绑定输入、curation 和 raw 文件哈希，本目录为应用这些请求后的结果。

## 真实维护链边界

C03 使用自建旧表与请求，但公开输入不再提供 outcome/merges/revisions。Agent 阅读旧表、来源和证据后独立形成 maintenance curation；首次 raw 之后才形成复核修订。脚本只落账，不代替 Agent 的语义维护决策。

## 维护请求

- `CR03-01`：Agent 首轮决策：‘批次影响’只作为旧笔记词形保留，不新建概念；为让首轮输出与复核修订可区分，首轮先维持现有别名，raw 后再通过显式 revision 加入 SCTI-T001 aliases，稳定 ID 不变。
- `CR03-02`：Agent 独立核对后决定合并到 SCTI-T003，保留旧 ID、词形、证据关联和前后值。
- `CR03-03`：Agent 独立核对后决定并入 SRC-STUART-2019 的 entry_aliases 和 merged_source_ids；canonical source count 为 5，21 条证据不复制。
- `CR03-04`：Agent 决定维持方法特定边界，不作普遍阈值或跨数据集稳定标记主张，无需字段修订。
- `CR03-05`：Agent 决定保留 pending/missing，不为了扩表而收录，也不从 cell type annotation 推断 ontology identifier。
- `CR03-06`：Agent 决定保留 abstract_direct 证据、摘要 read_scope 和版权说明，不补造全文细节或升级为 full_text_direct。
