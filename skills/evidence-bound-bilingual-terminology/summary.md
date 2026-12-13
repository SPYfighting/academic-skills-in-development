# C02-single-cell-integration-annotation-v1 运行摘要

- 模式：C02（C01 旧表审核 / C02 新建 / C03 维护）
- 领域：单细胞转录组数据整合与细胞类型注释 / Single-cell transcriptome data integration and cell type annotation
- 收录术语：6
- 待补证：1
- 独立来源：9
- 证据记录：25
- 变化记录：26
- 结构 QA：0 错误；1 警告

## 实际范围

公开输入只有任务范围、概念主题和来源卡/短摘录；候选、定义、证据关联由 Agent 读后另建，首轮原始输出之后才发现的修订另存 revision-requests.json。

本次复跑只读取公开 input.json 及（如有）单独保存的 Agent curation，不联网；C02 公开输入不含中英答案表。此前的在线检索与阅读范围在 sources.json 中逐条记录。摘要证据与正文证据分别标记，局部阅读不称为全文核验。

## 收录条目

- `SCTI-T001`：批次效应 / batch effect；中文名证据 direct_chinese_usage；证据 E001A, E001B, E001C。
- `SCTI-T002`：数据整合 / data integration；中文名证据 direct_chinese_usage；证据 E002A, E002B, E002C。
- `SCTI-T003`：整合锚点 / integration anchor；中文名证据 direct_chinese_usage；证据 E003A, E003B, E003C, E003D, E003E。
- `SCTI-T004`：细胞聚类 / cell clustering；中文名证据 direct_chinese_usage；证据 E004A, E004B, E004C, E004D, E004E。
- `SCTI-T005`：标记基因 / marker gene；中文名证据 direct_chinese_usage；证据 E005A, E005B, E005C, E005D。
- `SCTI-T006`：细胞类型注释 / cell type annotation；中文名证据 direct_chinese_usage；证据 E006A, E006B, E006C, E006D, E006E。

## 中文等价名称证据

逐项复核后，6 项为 direct_chinese_usage，0 项为工作译名。直接用法要求完整规范中文名出现在实际读取并保存的中文短引中；新增中文名称证据不承担英文定义或边界的证明责任。
工作译名必须保留该标记与限制；不得为追求覆盖率改名或编造中文来源。

## 待补证与限制

- `SCTI-T007`：细胞类型本体标识符 / cell type ontology identifier；missing；五个来源卡中的短摘录支持细胞类型注释，但没有定义细胞类型本体标识符、给出本体标识映射或说明其与标签迁移的边界；不能从 annotation 推断 ontology identifier。
- 中文规范名逐项区分 direct_chinese_usage 与工作译名；直接用法只证明中文名称，不自动证明定义、边界或译名偏好已获专家共识。
- 本流程执行结构、关联、原文短引和记录守恒检查，不替代专家对定义和中英概念对应的语义审查。
- 本次没有公平 A/B 对照，不声称质量、效率或稳定性增益。

## 修订链

raw-output 是首次 Agent 运行的未修订输出；复核后形成的独立修订请求已绑定输入、curation 和 raw 文件哈希，本目录为应用这些请求后的结果。
