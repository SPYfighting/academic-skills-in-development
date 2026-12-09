# v2 优化方案与假设卡：显式工单适配与执行前预检

日期：2026-12-09。状态：本地第二次提交候选，未平台提交、未 dry-run、未执行任何 git 操作。

## 1. 基线与反馈边界

- 基线：`outputs/submission/`，v1 / `research-cleaning-v1.0.0`，发布提交 `0879f77b362ee41437740626076ac3015f8f3cb2`。
- 已知结果：attempt `152497`，71/100，Harbor `scoreIsFinal=true`，只有 `Received and graded in full. Solid — refine for a more complete and rigorous solution.` 通用摘要。
- 反馈没有分项、错误案例或失败日志。因此不能把任何失分归因于工单、单位、QC、主键或文档；本卡只针对代码审计发现的可检验实现风险，不声称它是实际扣分原因。
- 候选目录：`outputs/v2/submission/`；目标 URL 第一行固定为 `https://github.com/SPYfighting/academic-skills-in-development/tree/research-cleaning-v2.0.0/skills/evidence-preserving-data-cleaning`。

## 2. 具体实现审计

v1 的科学执行器已有保守约束：显式映射、Decimal 换算、QC 后转换、声明主键、冲突保留、缺失/无效值不填补、最终 CSV/台账回算和契约字段保留。原样保留这些逻辑。

审计发现的单一路径风险是：Agent 需要从发现模板手工编译较复杂的嵌套 `cleaning_plan.json`。模板只有候选表和占位语义，不能提供科学规则；同时 v1 对计划中的未识别键没有统一拒绝机制。比如把 `sentinels` 写成 `sentinel`，该规则可能静默不生效，直到输出核查才暴露，且不同工单 schema 需要人工转录。

这不证明 v1 正式案例发生了漏项，只证明本地可以构造并检测该故障。

## 3. 唯一变量

**显式 workorder/schema 机械适配 + 每次清洗前强制预检。**

新增 `scripts/prepare_plan.py`：

1. 直接接受 `evidence-preserving-workorder/v1` 的 `tables`、`columns`、`duplicate_rules`，机械映射为原生 `sources`、`fields`、`duplicates`；也接受已审核的原生 v1 计划。
2. 只有 `format`、严格 `encoding`、`delimiter` 可从发现清单默认；它们仅是解析参数。字段顺序按工单保留，不作为可排序键处理。
3. 不自动读取分布或列名来补单位、换算因子、sentinel、QC、主键、表头语义或科学契约值。未声明科学规则保持未声明，预检清单明确显示数量为 0。
4. 对顶层、source、field、unit、QC、qc_by_key 和 duplicate 规则执行允许键校验；未知/拼错键、非支持 schema、不完整单位、无效 QC、非法主键、缺失映射列、未审核占位及原契约外映射均报错。
5. 适配成功写 `cleaning_plan.json` 与 `workorder_preflight.json`；失败将生成计划替换为空 `sources` 的不可执行检查点，避免旧计划被误跑，并可写保留原契约字段的 `error` 结果，不生成清洗表。
6. `clean.py` 在任何快照或清洗前再次预检并写 `execution_preflight.json`，直接调用清洗器也不能绕过。

## 4. 明确不变量 / 非目标

- 不修改科学清洗函数、统计口径、Decimal 因子应用、QC 判定、重复保留/删除规则、质量报告或七项 QA。
- 不自动猜单位、缺失含义、QC 限值、真实主键；不以 0、均值、中位数、插值或模型填补缺失/无效值。
- 同键冲突仍默认全部保留并请求人工确认；真值 0 保留；未知单位仍为空值加复核记录。
- 不扩展 JSON 记录、SQLite、PDF、Office 等数据源格式；仍只直接执行 CSV/TSV。
- 不加入统计建模、假设检验、模糊实体合并、分布异常判据或自动图表美化。
- 不伪造三正式案例、基础 Agent 对照或 v2 分数。

## 5. 可检验假设

若故障只是计划 schema/规则契约漏项，则：

- 正例：同一科学规则的显式 schema 与原生 schema 适配后，全部运行产物逐文件 SHA-256 一致；预检清单正确列出 5 字段、1 sentinel 字段、1 单位字段、1 QC 字段、1 重复规则和 8 个原契约字段。
- 反例：`sentinel` 拼写、缺少单位 `factors`、未声明重复键、原契约外映射、未知 schema 必须在清洗前失败；不得生成 `cleaned/`，输入 SHA-256 不变，错误 `result.json` 保留所有原契约字段。
- 不猜补：删除单位/sentinel/QC/主键规则后，适配结果仍无这些规则，预检对应计数为 0，而不是从合成数据自动恢复。
- 科学护栏：适配运行仍保留两个 `S-08/s-08` 冲突行、未知单位空白、sentinel 空白和真值 0；无 imputation/interpolation 动作。
- 回归与确定性：v1 三项测试原样通过；新增六项测试通过；同一显式工单重复适配及重复执行字节一致。

## 6. 验证方法

```bash
python3 -B outputs/v2/submission/tests/test_pipeline.py
python3 -B outputs/v2/submission/tests/test_workorder_preflight.py
python3 -B outputs/v2/submission/scripts/validate_submission.py outputs/v2/submission
```

另用 `diff -qr outputs/submission outputs/v2/submission` 审计变更范围，并检查全部文件 UTF-8、文本、无符号链接、≤50 个、单文件 ≤500KB、总计 ≤2MB、无凭证样式字符串。实际结果写入 `work/v2-验证记录.md`。

## 7. 风险、限制与回滚条件

- 适配器只直接识别一种显式 JSON schema 和原生 schema。实际其他 schema/非 JSON 工单仍需忠实、经审核的转录；预检不能证明人工转录完整。
- 规则清单计数能暴露“未声明”，不能在缺少外部明确要求时判断是否应当声明；0 不是自动错误。
- 严格未知键拒绝会使依赖 v1 静默忽略额外元数据的旧计划失败，这是有意的 fail-closed 行为，但可能增加一次适配工作。
- 若 v1 回归失败、适配运行与原生运行科学产物不一致、任何缺失被填补、冲突被删、未知单位被换算、契约字段丢失、确定性失败或包限制失败，则 **v2 整体不进入提交**。
- 回滚时完整保留并使用 `outputs/submission/` v1；v2 是独立目录，不覆盖 v1。若仅适配层有故障而原生计划预检正常，可将经审核的原生计划作为临时路径，但不通过放宽科学规则或跳过预检掩盖故障。
- 平台若后续给出具体分项/错误证据，再另立单变量假设；当前不得根据 71 分通用摘要继续叠加功能。
