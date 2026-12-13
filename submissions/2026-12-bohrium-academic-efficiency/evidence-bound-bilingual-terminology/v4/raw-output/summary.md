# C02-single-cell-integration-annotation-v1 运行摘要

- 模式：C02（C01 旧表审核 / C02 新建 / C03 维护）
- 领域：单细胞转录组数据整合与细胞类型注释 / Single-cell transcriptome data integration and cell type annotation
- 收录术语：6
- 待补证：1
- 独立来源：5
- 证据记录：21
- 变化记录：7
- 结构 QA：0 错误；1 警告

## 实际范围

公开输入只有任务范围、概念主题和来源卡/短摘录；候选、定义、证据关联由 Agent 读后另建，首轮原始输出之后才发现的修订另存 revision-requests.json。

本次复跑只读取公开 input.json 及（如有）单独保存的 Agent curation，不联网；C02 公开输入不含中英答案表。此前的在线检索与阅读范围在 sources.json 中逐条记录。摘要证据与正文证据分别标记，局部阅读不称为全文核验。

## 收录条目

- `SCTI-T001`：批次效应 / batch effect；证据 E001A, E001B, E001C。
- `SCTI-T002`：数据整合 / data integration；证据 E002A, E002B, E002C。
- `SCTI-T003`：锚点 / anchor；证据 E003A, E003B, E003C, E003D。
- `SCTI-T004`：细胞聚类 / cell clustering；证据 E004A, E004B, E004C, E004D。
- `SCTI-T005`：标记基因 / marker gene；证据 E005A, E005B, E005C。
- `SCTI-T006`：细胞注释 / cell annotation；证据 E006A, E006B, E006C, E006D。

## 待补证与限制

- `SCTI-T007`：细胞类型本体标识符 / cell type ontology identifier；missing；五个来源卡中的短摘录支持细胞类型注释，但没有定义细胞类型本体标识符、给出本体标识映射或说明其与标签迁移的边界；不能从 annotation 推断 ontology identifier。
- 中文规范名是整理者翻译选择；只有明确关联中文来源的条目才具有中文用法证据，其余为语义对应的整理判断。
- 本流程执行结构、关联、原文短引和记录守恒检查，不替代专家对定义和中英概念对应的语义审查。
- 本次没有公平 A/B 对照，不声称质量、效率或稳定性增益。

## 首次 Agent 建表原始输出

这是首次实际运行 revision-free curation.json 得到的未修订输出；运行时没有 revisions 或 revision-requests，也未使用 skip-revisions。随后复核另写 revision-requests.json，最终表及 changes.json 保存修订前后值。
