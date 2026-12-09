# 首次提交方案地图

日期：2026-12-09。题目：`challenge-f4bca185`，ARMI：`ARMI:2611.000069v1`。本文件只记录调研与本地验证，不包含平台正式案例、白板或答案。

## 题面与评分约束

- 路线：`harbor_external_verifier`，正式提交应走 CLI；本任务禁止创建平台提交，故未执行 submit/dry-run，也未创建 attempt。
- 固定 3 个案例，每条件 3 次；64 次模型请求、900 秒、每次 16384 tokens。Skill 安装到 `/skills/weekly-skill`，实际输入 `/input`，工作目录 `/app/work`，最终 `/app/output/result.json` 必须保留原 output_contract 字段与 case_id。
- 评分：实际效果 40、使用增益 25、创新增益 15、可靠体验 10、生态贡献 10；公开 GitHub 链接额外最高 5。
- 核心验收不是单点单位换算，而是可统计表 + 行级变更 + 待确认清单；换算保留原值/公式/精度，重复抽取与独立实验不可错并。
- 文本资源最多 50 个、单文件 500KB、总计 2MB、无符号链接；不能提交正式测试答案。
- 资源清单给出 interface-example、execution-contract、scientific-python、官方 harness 等名称，但本地 resources 只有 task.md/challenge.json/config.json，没有单独 interface-example 或 execution-contract 文件。因此只依据 task.md 中完整 Runtime contract 实现，不虚构未提供接口内容。

## 实际开源检索与复用边界

### OpenRefine 3.10.1

实际读取：

1. https://github.com/openrefine/openrefine
2. https://api.github.com/repos/OpenRefine/OpenRefine/releases/latest —— 读取时 latest 为 3.10.1。
3. https://api.github.com/repos/OpenRefine/OpenRefine/git/ref/tags/3.10.1 —— commit `bde8a36dc188f7846aeafc2910969e7d0fbc8e7c`。
4. https://openrefine.org/docs/manual/transforming —— 确认转换、拆分/连接、结构化值等交互清洗能力。
5. https://openrefine.org/docs/manual/exploring#duplicates —— 阅读重复与 facet 相关文档。
6. https://raw.githubusercontent.com/OpenRefine/OpenRefine/3.10.1/LICENSE.txt —— BSD 3-Clause。

可复用：操作历史、显式转换、按列子集判重的思想。不可直接复用：Java 应用/GREL 不适合本题最小无依赖 Skill；通用聚类可能把同值独立实验错并。未复制代码。

### Pint 0.26.2

实际读取：

1. https://pint.readthedocs.io/en/0.26.2/getting/overview.html —— 确认 quantity、单位运算、前缀、可扩展定义和 BSD 3-Clause 说明。
2. https://api.github.com/repos/hgrecco/pint/git/ref/tags/0.26.2 —— annotated tag `adbd4ceb68a719c0c1b39e0871c4b12d4b2d13fd`。
3. https://api.github.com/repos/hgrecco/pint/git/tags/adbd4ceb68a719c0c1b39e0871c4b12d4b2d13fd —— commit `af817a6094fbc40005fadd7bcc59b138dbff233e`。
4. https://raw.githubusercontent.com/hgrecco/pint/0.26.2/LICENSE —— BSD 3-Clause。

可复用：量纲与可扩展单位 registry 的设计思想。不可直接复用：引入完整 registry 会增加安装/版本面，默认转换也不会自动保存文献行身份、原始精度和科学冲突。未复制其单位数据库或解析代码。

### pandas 3.1.2（补充参考）

实际读取：

1. https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.duplicated.html —— `subset` 与 `keep` 语义。
2. https://api.github.com/repos/pandas-dev/pandas/git/ref/tags/v3.1.2 —— annotated tag `fa0ed0ef95c0f1b791606a7af5caca0f35eaa1b9`。
3. https://api.github.com/repos/pandas-dev/pandas/git/tags/fa0ed0ef95c0f1b791606a7af5caca0f35eaa1b9 —— commit `c00460c6f8607524c07f0b506fb232256e1dded2`。
4. https://raw.githubusercontent.com/pandas-dev/pandas/v3.1.2/LICENSE —— BSD 3-Clause。

可复用：按解释性列子集判重、保留首行的表语义。不可直接复用：通用 duplicated/drop_duplicates 不理解 source_record_id 和实验上下文，且 CSV 浮点读写可能弱化字面值/精度。未复制代码。

完整 URL、许可证与边界同步写入提交包 `NOTICE.md`。

## 方案族比较

| 方案族 | 评分匹配 | 主要失败模式 | 依赖/维护 | 决策 |
|---|---|---|---|---|
| A. 版本化确定性规则 + Decimal + 行级溯源 | 正确性、可核验性、稳定性、规则可复用直接对应；可一次产出全部表 | 新字段/单位覆盖不足；保守候选会增加人工复核；复杂材料发现受限 | 标准库；JSON 规则易审阅 | **选为首次基线** |
| B. pandas/OpenRefine 通用表清洗 | 开发快、常规表格和交互清洗成熟，任务完成度较好 | 默认同值去重会错并独立实验；浮点/显示精度与原行追踪需另做；交互历史难自动嵌入 result | pandas 或 Java 应用；需额外溯源层 | 不单独采用，可借鉴列子集/操作历史 |
| C. Pint + 自研表格/溯源 | 单位覆盖广，换算可靠性高 | 仍不能解决字段冲突、重复实验、原值精度和 output_contract；环境包版本差异 | 第三方运行依赖；单位 registry 较大 | 作为后续单位覆盖不足时的对照，不作零依赖基线 |
| D. 开放式 LLM 逐行判断 | 对新同义词和半结构化文本灵活，可能提升字段召回 | 同输入可重复性、凭标签造值、单位算术与冲突幻觉；难稳定审计 | 消耗模型预算，需人工复核 | 只允许 Agent 提出显式规则/案例回答，不直接进入确定数值 |

### 基线为何不是“最容易”的通用脚本

评分中 40 分实际效果强调端到端与可核验，25 分使用增益要求稳定优于基础 Agent。仅 pandas 去重或仅 Pint 换算会在独立重复实验、冲突、来源追溯上失分。A 的保守未知处理虽然可能降低自动覆盖率，却能避免最严重的静默错值；通过案例规则覆盖保持可扩展性。

## 首次假设卡

- **基线版本/commit**：本地新 Skill v1.0.0；无 git commit（本任务禁止 git push，也未创建提交）。
- **唯一核心变量**：引入“版本化规则 + 原始行身份 + 实验上下文”的确定性引擎，而非依赖开放式逐行生成。
- **对应评分点**：换算正确/精度、字段与同义词、重复抽取/独立实验、来源与行级变更、异常与契约完整性。
- **预期行为**：复合单位、数量级和区间得到可复算结果；缺值/未知/冲突留空并复核；确认重复副本排除，独立实验保留；所有原契约字段出现在 result。
- **预期分数**：不编造平台分数。本地目标是 7 项测试通过、两次输出逐字节一致、合成契约无错误。
- **验证**：11 行合成案例；自动发现 case/task/schema/CSV；空输入；函数级温度/量纲测试；重复运行比较。
- **主要风险**：真实案例的嵌套结构不在发现规则内；任务专属字段需要 Agent 补充；默认单位/同义词有限；保守候选可能增加复核量。
- **失败判据**：出现无来源改动、未知单位产生数值、独立实验被排除、缺值生成换算、确定性差异或契约缺字段。
- **回滚条件**：若规则引擎出现上述错误，回到仅字段映射 + 原值/来源 + 复核清单的保守 v1，不开放自动排除；后续每次只修最大缺口。

## 本地结果与反馈前停止规则

实际合成结果：11 行输入，9 行换算，1 行确认重复副本排除，2 行独立实验均保留，1 行未知单位、2 行冲突、1 行缺值，6 行分析就绪，状态 `partial`，基础契约通过。无平台基础 Agent 对照、无正式分数。尚未创建平台提交、未 push。看到正式反馈前不并行准备多个提交变体；后续最多按题目档案的 5 次预算串行迭代。
