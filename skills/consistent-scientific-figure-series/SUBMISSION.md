## 好任务

本 Skill 面向同一论文或研究汇报中多张科研示意图的素材复用与风格统一：已有图需要统一，某张图被替换，或新增一张图继续沿用已确认的对象画法、图标、配色和字体。典型输入是一组源图/参考图、允许使用的对象素材、对象科学含义、需保留的文字与关系，以及案例级 `output_contract`。

期望产出是实际生成的系列 SVG 与 PNG、资产—对象—画稿映射、显式样式配置、真实生成记录、QA 和符合案例字段要求的 `result.json`。科学陈述、标签/数值/单位、布局方向、节点数及边方向进入内容保护清单。新增与替换通过 `inherits_from`、相同样式版本及稳定对象/渲染令牌沿用配置。

不处理无输入依据的科学机制创造、数据推断、统计绘图数值数字化，也不把“顶刊风格”置于内容保护之上。没有可用生图工具时允许诚实的部分交付，但不把手工 SVG 冒充完成的模型生图。这个任务值得做，因为系列图维护的主要成本不仅是美观，而是对象身份、语义和样式规则在多次修改后仍可追溯、可复用。

## 好作品

`SKILL.md` 是执行入口，按“发现案例 → 冻结映射/保护/样式 → 当前图实际调用生图模型并检查草稿 → 可编辑 SVG 重建与 PNG 导出 → 逐图检查点 → 下一图 → 全系列视觉复核与最终完成门”执行。模型结果必须实际用于画稿；只写提示词或只运行确定性脚本不算完成。v2 唯一变量是每图完成后、下一模型调用前原子落盘当前产物与部分结果，并把 `success` 绑定到全图产物/契约 QA、每图真实调用记录和视觉复核；样式系统、映射 schema 和 v1 契约检查未改。

- `scripts/discover_case.py`：发现输入、原始 `output_contract`、必需产物和结果字段。
- `scripts/validate_config.py`、`schema_check.py`、`schemas/`：校验映射/样式 schema、对象/资产/节点/边引用、节点数、保护文本和新增替换继承关系。
- `scripts/qa.py`：检查可编辑矢量结构、实时文本、语义图层、节点身份和数量、对象/样式/渲染令牌、调色板、字体声明、边端点/方向/箭头、保护文本、PNG chunk/CRC、生成记录以及文件和结果字段契约。
- `scripts/build_result.py`：从本次映射和生成记录组装实际结果；合成记录强制 `partial`，未知必需字段必须显式补值。
- `scripts/checkpoint.py`：v2 新增的唯一执行机制；每图原子写入配置、调用记录、`result.json` 与 `qa.json`，`result.checkpoint.model_calls` 只计明确 `model_call: true` 且非合成的调用记录，缺图、缺真实记录或未视觉复核时拒绝最终成功。
- `scripts/package_qa.py`：检查 frontmatter、三段提交说明、文本类型、UTF-8、数量/大小、符号链接、二进制、凭证样式串和 GitHub 链接。
- `references/`：模型调用协议、内容与样式规则、SVG 语义标注及 QA 边界。
- `examples/minimal_series/`：三张手写合成 SVG 及输入/配置，仅用于测试，不是正式答案。

配置复用的关键是把“资产文件”“科学对象”“图中节点实例”分开：同一对象可出现在多张图或多次出现，仍共享资产 id、样式令牌和渲染令牌。`restyle` 保留原科学内容；`replace` 以替换源和案例明示变化为准；`add` 的科学内容仅来自案例，两者均继承已确认的视觉系统。

## 好效果

v1 attempt `152500` 的平台事实为 **64.75/100**、`scored / partial`、`trace_factor=1`，配额 1/5；摘要仅为通用文本 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`，没有分项。因此 v2 不把任何提升归因于未知评分权重，也不声称已经获得 v2 分数。

2026-12-10 在本地使用 Python 3 复跑 v1 与 v2 结构测试。v1 复跑仍为 `ok: true`、3 图、100 项正向检查、`model_calls: 0`。v2 实际命令为：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v2/submission/scripts/selftest.py --work "$PWD/work/v2-test-results/final"
```

v2 结果为 `ok: true`、`model_calls: 0`、`positive_figures: 3`，原 100 项正向检查继续全过。原故障注入均被检出：保护文本改变、节点丢失、边反向、PNG 缺失、样式令牌错误、映射节点数不一致、`result.json` 必需字段删除，以及合成运行未获本地许可时冒充真实。新增正向测试实际依次写入 fig-a、fig-b、fig-c 三个检查点，前两次保持 `partial` 且已落盘图片不丢，第三次结构 QA 全过但仍因合成属性保持 `partial`。新增负向测试分别拒绝合成全图请求成功、缺 PNG 请求成功、以及把没有 `model_call: true` 的伪造非合成记录用于成功收尾。结果保存在 `work/v2-test-results/final/summary.json`、各命令日志与包审计 JSON。

本会话没有官方固定案例包（此前下载受 Vouch 凭据限制），没有调用生图模型，真实执行路径和真实图片质量仍为**未验证**；v2 平台效果亦未验证。本地 PNG 只是测试解析器用的临时合成图，不是模型生成科学答案，未放入提交包。当前自动检查不能判断科学陈述是否真正正确、素材是否语义恰当、图像是否美观，也不能完整计算 CSS、检测所有重叠或验证字体渲染；这些由 Harness Agent 对最终 PNG 逐图复核。内部 schema 校验器只实现随包 schema 所需子集，复杂案例的特殊 `output_contract` 字段可能仍需 Agent 显式映射。
