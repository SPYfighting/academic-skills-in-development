# v4 假设卡：只补齐 SCTI-T007 的本体标识符证据

## 基线与范围

- 冠军基线：v3 attempt `159605` / job `129766` = **84，final**；较 v2 attempt `159328`=81 为 **+3**；v1=80，配额 **3/5**。`attempts.md` 已按这些实际结果更正。
- 已从 `outputs/v3/submission/` 完整分支到 `outputs/v4/submission/`；v1–v3 保留。目标 tag：`evidence-bound-bilingual-terminology-v1.3.0`。
- 不 Git、不发布、不平台提交、不多轮审核。本轮只允许解决 `SCTI-T007` 的实际证据缺口，不批量加术语，不改其他六条及 C01/C03 维护决策。

## 唯一变量

读取 v3 `pending.json` 与 `curation.json` 后确认：T007 原候选为“细胞类型本体标识符 / cell type ontology identifier”，原始缺口是缺少本体标识符定义、实际名称—本体映射和与普通标签注释的边界。只对该项检索真实中英文原始论文/权威综述；若定义、实例与边界证据充分则转为 collected，否则维持 pending。

## 可检验判定

1. 英文原始论文须直接出现 Cell Ontology identifier 的实际映射用途；中文材料须为真实期刊或论文官方配套材料，不能用搜索摘要冒充正文。
2. 权威综述须支持标识符的无歧义/稳定含义，并给出可回查的 CL 标识实例；保存短引、locator、阅读范围和 DOI URL。
3. 中文完整规范名若未在来源中逐字出现，必须标 `working_translation` 并写明“工作译名”，不得把“本体标识”等语境短引伪装成完整规范名直接证据。
4. 收录后边界必须区分本体标识符与自由文本细胞名称、聚类/表达相似性/标签迁移；CellOntologyMapper 同时处理 CL 与 Cell Taxonomy，不把二者混称。
5. 保持公开 `input.json`、首轮 `curation.json` 和 `raw-output/` 不变；所有新证据与 pending→collected 决策只进入原五哈希绑定的 post-raw `revision-requests.json`，由构建器生成 final。

## 验证、风险与回滚

- 聚焦执行 C02 构建与独立 QA、T007 证据正反例、其他六条逐值不变、C01/C03 及 raw/post-raw 维护回归、当前 `work/traces/v4.jsonl` 官方 CLI `trace validate`、shared preflight `--smoke`；包文件数不得超过 50。
- 若只能找到二手报道而没有可回读原始定义/映射，或名称/实例不能逐字核验，则维持 pending；不得为了提分编证据。
- 若哈希绑定、旧六项或维护回归受损，回到完整保留的 v3；无公平 A/B，不预测或声称分数提升。
