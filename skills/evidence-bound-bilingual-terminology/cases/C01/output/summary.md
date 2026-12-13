# C01-self-created-legacy-audit-v1 运行摘要

- 模式：C01（C01 旧表审核 / C02 新建 / C03 维护）
- 领域：单细胞转录组数据整合与细胞类型注释 / Single-cell transcriptome data integration and cell type annotation
- 收录术语：4
- 待补证：1
- 独立来源：4
- 证据记录：14
- 变化记录：7
- 结构 QA：0 错误；1 警告

## 实际范围

C01 使用本次研究过程中明确标记的自建旧表快照，不是主办方模拟旧表；审核 4 个规范概念、1 个重复旧行和 1 个待补证候选。

本次复跑只读取公开 input.json 及（如有）单独保存的 Agent curation，不联网；C02 公开输入不含中英答案表。此前的在线检索与阅读范围在 sources.json 中逐条记录。摘要证据与正文证据分别标记，局部阅读不称为全文核验。

## 收录条目

- `SCTI-T001`：批次效应 / batch effect；证据 E001A, E001B, E001C。
- `SCTI-T002`：数据整合 / data integration；证据 E002A, E002B, E002C。
- `SCTI-T003`：整合锚点 / integration anchor；证据 E003A, E003B, E003C, E003D。
- `SCTI-T004`：细胞聚类 / cell clustering；证据 E004A, E004B, E004C, E004D。

## 待补证与限制

- `SCTI-T007`：细胞类型本体标识符 / cell type ontology identifier；missing；已读文献支持细胞类型注释，但没有提供细胞类型本体标识符的定义、标识映射或它与标签迁移的边界；不能从 annotation 推断 ontology identifier。
- 中文规范名逐项区分 direct_chinese_usage 与工作译名；直接用法只证明中文名称，不自动证明定义、边界或译名偏好已获专家共识。
- 本流程执行结构、关联、原文短引和记录守恒检查，不替代专家对定义和中英概念对应的语义审查。
- 本次没有公平 A/B 对照，不声称质量、效率或稳定性增益。
