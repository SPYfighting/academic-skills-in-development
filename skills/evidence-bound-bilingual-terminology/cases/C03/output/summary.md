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

C03 是明确标注的自建软件夹具，用 6 项带预置 outcome 的请求和 merges 验证执行器的别名、去重、守恒及前后值记录；这些输入不证明独立 Agent 维护能力，也不是主办方固定案例。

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
- 中文规范名是整理者翻译选择；只有明确关联中文来源的条目才具有中文用法证据，其余为语义对应的整理判断。
- 本流程执行结构、关联、原文短引和记录守恒检查，不替代专家对定义和中英概念对应的语义审查。
- 本次没有公平 A/B 对照，不声称质量、效率或稳定性增益。

## 夹具边界

C03 是自建软件夹具。输入中的 outcome/merges 只证明执行器能按给定操作落账，不证明独立 Agent 维护能力。

## 维护请求

- `CR03-01`：将‘批次影响’加入 SCTI-T001 别名，稳定 ID 不变。
- `CR03-02`：合并到 SCTI-T003，并在 merged_term_ids 和 changes 中保留旧 ID。
- `CR03-03`：并入 SRC-STUART-2019 的 entry_aliases；canonical source count 保持 5。
- `CR03-04`：维持方法特定边界，不作普遍阈值主张；无需字段修订。
- `CR03-05`：保留 pending/missing，不为了扩表而收录。
- `CR03-06`：保留 abstract_direct 证据和摘要阅读范围，不补造全文细节。
