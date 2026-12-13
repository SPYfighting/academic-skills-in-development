# 证据与语义审核规则

## 1. 先读，再收录

1. 只使用实际获得的论文记录、摘要或正文。记录检索工具、日期、DOI URL、入口和阅读范围。
2. 短引逐字复制；定位到 Abstract 的第几句，或正文/Methods 的命名小节与段落。不得编造页码。
3. 只读摘要时标 `abstract_direct`；读过正文相关小节才标 `full_text_direct`。PMC 可读不代表已读全文。
4. 来源卡和 `sources.json` 是同一材料的不同表示；同一 DOI 的 PubMed、PMC、出版商入口不是独立论文。

## 2. 区分直接证据与整理推断

- **直接证据**：原文明确给出名称、定义、方法输入输出或限制。
- **来源支持的改写**：定义与边界根据直接证据压缩或组合，不放在引号内。
- **整理者翻译/工作译名**：英文来源支持概念，但没有实际中文来源直接使用完整中文名称；在 `chinese_name_status=working_translation` 和 `chinese_name_basis` 明示“工作译名”，并保留限制或 pending，不伪造中英同句对应。
- **中文直接用法**：实际读取的中文题名、摘要或正文直接使用完整规范名，方可标 `chinese_name_status=direct_chinese_usage`；quote 必须含完整名称，supports 标 `zh_name`。只有别名或句中语境时分别标 `zh_alias`/`zh_context`，不冒充规范名证据。
- **未证实扩展**：例如从 cell type annotation 推断 cell ontology identifier；必须 pending。

关键词共现不能证明概念相同。方法名（如 SC3、SingleR）不能无边界地替代通用概念。

## 3. 本公开库的实际语义边界

- **批次效应 / batch effect**：跨来源系统差异可能妨碍整合和解释；真实生物差异不能一律视作技术噪声，也不能默认各批次组成相同。
- **数据整合 / data integration**：须区分校正表达矩阵、低维嵌入和联合图；后两者不自动成为基因层面差异分析的校正表达值。
- **整合锚点 / integration anchor**：Seurat 语境的跨数据集细胞对对应；不是所有“匹配”的泛称，非重叠群体不应参与。
- **细胞聚类 / cell clustering**：计算分组不自动等于已验证细胞类型；SC3 默认不进行归一化或批次校正。
- **标记基因 / marker gene**：SC3 阈值是方法设定而非通用标准；候选 cluster marker 不自动成为跨组织通用谱系标记。
- **细胞类型注释 / cell type annotation**：与无标签聚类不同；参考注释依赖参考数据覆盖与特性，未知类型不应被强行分配。
- **细胞类型本体标识符 / cell type ontology identifier**：本任务来源没有提供定义和映射证据，保留 pending/missing。

## 4. 修订与维护

首次 Agent 建表或维护的原始输出只读保留；首轮 curation 不含 revisions，也不使用 skip 标志模拟 raw。C03 公开输入只含旧表、来源、证据和原始请求，Agent 阅读后独立决定合并、保留、pending 与请求结果，不能在输入预写最终 outcome/merges。实际审阅 raw 后发现名称过宽、阈值外推、遗漏别名或概念混淆时，另写哈希绑定的修订请求再应用；changes 必须含修改前后值和依据。没有语义依据时不得仅因词形相似而合并。

访问失败、未读或缺来源不触发猜测，也不能成为静默删条目的理由。局部阅读时交付出 `partial` 是诚实状态，不是失败掩饰。

## 5. 效果声明

只有相同输入、模型、工具、资源和预算且唯一变量为 Skill 的 A/B 原始记录，才可支持质量或效率增益。本包没有这种对照，因此只报告实际运行、结构 QA 和已知限制。
