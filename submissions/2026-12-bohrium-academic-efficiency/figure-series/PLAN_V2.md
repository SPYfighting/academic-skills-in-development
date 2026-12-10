# v2 优化方案与假设卡

日期：2026-12-10。范围仅 `challenge-c6011c12` / `ARMI:2612.000021v1`。本卡对应本地候选 `outputs/v2/submission/`，不是已提交版本。

## 1. v1 事实基线

- v1 包：`outputs/submission/`；发布提交 `0879f77b362ee41437740626076ac3015f8f3cb2`，tag `figure-series-v1.0.0`。
- attempt `152500`：**64.75/100**，`scored / partial`，`trace_factor=1`；页面配额按 1/5、剩 4 次保守处理。
- 平台摘要原文：`Received and graded in full. Solid — refine for a more complete and rigorous solution.` 没有分项、案例失败列表或预算日志。
- v1 本地结构基线复跑：3 张合成图、100 项正向检查、原文本/节点/反向边/缺 PNG/坏样式/坏映射/坏契约/合成冒充保护均通过，`model_calls=0`。
- 官方固定案例包此前因 Vouch 凭据限制未获得。v1 和本次本地测试都没有真实图像模型调用验证，不能由结构测试推断真图质量。

## 2. 唯一变量

**逐图检查点与完整真实性完成门**：每幅变更图完成真实模型草稿检查、可编辑 SVG 和 SVG 导出 PNG 后、下一幅模型调用前，立即用 `scripts/checkpoint.py` 原子保存当前映射、样式、调用记录、`result.json` 和 `qa.json`；已完成图在后续图中继续保留。中间状态固定为 `partial`。只有全部产物与结果字段 QA 通过、每图存在 `model_call: true` 且 `synthetic: false` 的 completed 调用记录、最终 PNG 视觉复核通过后，`--request-success` 才能生成 `success`。

调用日志改为“一次实际模型请求一条记录”，失败请求也记录；`result.checkpoint.model_calls` 只统计明确实际请求记录，不把手工 SVG、工具不可用或合成 fixture 计为模型调用。这是检查点真实性绑定的一部分，不改变模型调用次数、提示词、风格或素材选择策略。

### 明确不改的维度

- 不改 `asset_map.json` / `style.json` schema、资产—对象—图映射和样式令牌继承。
- 不改 SVG 语义、保护文本、节点/边身份、反向边检测、可编辑矢量与 PNG 规则。
- 不改 `contract.py`、`qa.py`、`validate_config.py`、`build_result.py` 的 v1 契约检查实现。
- 不引入新的生成/重试/复用策略，不调整样式系统，不猜测隐藏案例。

代码层面新增 `checkpoint.py`，只在 `selftest.py` 增加该变量测试，`package_qa.py` 仅更新必需的 v2 URL，其余为入口/说明文档变更。

## 3. 对应评分点与可检验假设

对应题面明确观察点“**图稿和配置是否符合交付要求**”：实际系列 SVG/PNG、可复用映射/样式和符合 `output_contract` 的 `result.json`。机制针对 64 次模型请求 / 900 秒预算下“后段失败或超时导致已完成产物未保存、最终 result 与缺图状态不一致”的风险。

假设：若 Harness 按入口逐图执行，检查点可在不增加模型请求的前提下，使第 N 幅图之后立即可恢复地保有前 N 幅图和诚实的部分结果；完成门会阻止缺图或伪记录被标成成功。预期是交付完整性与可恢复性提高，**不设分数提升数字**。

本地可检验行为：

1. 只完成 fig-a 时，fig-a SVG/PNG 与配置/result/QA 存在，result 为 `partial`，`delivered_figure_ids=[fig-a]`；后续 fig-b、fig-c 检查点不删除前图。
2. 三图合成结构 QA 全过仍为 `partial`、`model_calls=0`；合成记录即使请求成功也被拒绝。
3. 缺 PNG 或缺少 `model_call: true` 的非合成外观记录不能成功收尾。
4. v1 的 100 项正向检查与全部故障注入继续通过，包限制继续通过。

## 4. 为何不猜测评分细则

64.75 与通用摘要不能定位是素材、风格、内容保护、交付还是开源项失分，也没有官方子项权重/案例日志。本轮因此只选择题面明示的交付与预算约束，不声称该变量一定补足某个未知分项，不同时修改多个可能评分维度。v2 的真实提升只能由后续真实 Harness 运行与串行平台反馈判断；当前不平台提交。

## 5. 验证与证据边界

实际执行：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/submission/scripts/selftest.py --work "$PWD/work/v2-test-results/v1-baseline"
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v2/submission/scripts/selftest.py --work "$PWD/work/v2-test-results/code-check"
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v2/submission/scripts/selftest.py --work "$PWD/work/v2-test-results/final"
```

三条均已实际执行且 `ok=true`、`model_calls=0`；最终复跑和独立包审计结果见 `work/v2-验证记录.md` 与 `work/v2-test-results/final/`。合成 PNG 只验证解析/状态/契约，不是模型输出。真实图像模型路径在本会话无法验证，明确列为未验证。

## 6. 风险

- 每图都对当前全系列运行确定性 QA，图很多时会增加本地 CPU/IO，可能侵蚀 900 秒预算；不增加模型请求但不保证总时延改善。
- Agent 必须如实写 `model_call: true/false` 并在每图后调用检查点；记录是审计信息，不是密码学证明。
- 原子 JSON 替换只保护配置/result/QA 快照，不能证明位图视觉质量，也不能恢复 Agent 尚未写入的 SVG/PNG。
- 中间 `result.figures` 仍按 v1 builder 列出完整计划，缺图由 `partial`、`checkpoint.delivered_figure_ids` 和失败 QA 明示；案例消费者若误解计划为已交付仍有风险。
- 新增 `result.checkpoint` 扩展字段可能与未知案例消费者不兼容；未见过官方固定案例，无法排除。
- 缺少真实 Harness 验证，无法证明入口指令一定被遵循、900 秒内全部图完成或视觉分数提高。

## 7. 回滚条件与基线

出现任一情况即不提交/停用 v2，回到 v1 发布提交 `0879f77b362ee41437740626076ac3015f8f3cb2`：

1. 任一 v1 结构回归、内容保护或故障注入失效；
2. 检查点把完整合成结构误标成功、把合成记录计入真实 `model_calls`，或缺图仍能成功收尾；
3. 包审计超过 50 文件、500 KiB/文件、2 MiB 总量，或出现非 UTF-8、二进制、符号链接、凭证、正式答案；
4. 真实 Harness 中检查点开销导致预算恶化、合法完整真实系列被误拒、或新增 result 扩展与案例消费者冲突；
5. v2 平台得分回退且没有证据区分实现回归与评估波动。

回滚时只恢复 v1，不用同时改样式、映射或契约来掩盖失败。若后续反馈明确指向其他维度，再另开单变量假设卡。
