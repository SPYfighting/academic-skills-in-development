## 好任务

本 Skill 面向同一论文或研究汇报中多张科研示意图的素材复用与风格统一：已有图需要统一，某张图被替换，或新增一张图继续沿用已确认的对象画法、图标、配色和字体。典型输入是一组源图/参考图、允许使用的对象素材、对象科学含义、需保留的文字与关系，以及案例级 `output_contract`。

期望产出是实际生成的系列 SVG 与 PNG、资产—对象—画稿映射、显式样式配置、真实生成记录、QA 和符合案例字段要求的 `result.json`。科学陈述、标签/数值/单位、布局方向、节点数及边方向进入内容保护清单。新增与替换通过 `inherits_from`、相同样式版本及稳定对象/渲染令牌沿用配置。

不处理无输入依据的科学机制创造、数据推断、统计绘图数值数字化，也不把“顶刊风格”置于内容保护之上。没有可用生图工具时允许诚实的部分交付，但不把手工 SVG 冒充完成的模型生图。这个任务值得做，因为系列图维护的主要成本不仅是美观，而是对象身份、语义和样式规则在多次修改后仍可追溯、可复用。

## 好作品

`SKILL.md` 是执行入口，按“发现案例 → 冻结映射/保护/样式 → 每图实际调用生图模型并检查草稿 → 可编辑 SVG 重建与 PNG 导出 → result 组装 → 自动 QA 与人工视觉复核”执行。模型结果必须实际用于画稿；只写提示词或只运行确定性脚本不算完成。

- `scripts/discover_case.py`：发现输入、原始 `output_contract`、必需产物和结果字段。
- `scripts/validate_config.py`、`schema_check.py`、`schemas/`：校验映射/样式 schema、对象/资产/节点/边引用、节点数、保护文本和新增替换继承关系。
- `scripts/qa.py`：检查可编辑矢量结构、实时文本、语义图层、节点身份和数量、对象/样式/渲染令牌、调色板、字体声明、边端点/方向/箭头、保护文本、PNG chunk/CRC、生成记录以及文件和结果字段契约，并内置样式令牌绑定检查。
- `scripts/style_bind.py`：把 `style.json` 令牌真正绑定到标注过的 SVG 元素（`--check` 判偏差、`--apply` 幂等修复），只改白名单表现属性，不碰元素、id、`data-*`、文本和几何；版心不足时用整组 `transform="translate(...)"` 平移修复并记录前后间距。
- `scripts/build_result.py`：从本次映射和生成记录组装实际结果；合成记录强制 `partial`，未知必需字段必须显式补值。
- `scripts/package_qa.py`：检查 frontmatter、三段提交说明、文本类型、UTF-8、数量/大小、符号链接、二进制、凭证样式串和 GitHub 链接。
- `references/`：模型调用协议、内容与样式规则、SVG 语义标注及 QA 边界。
- `examples/minimal_series/`：三张手写合成 SVG 及输入/配置，仅用于测试，不是正式答案。

配置复用的关键是把“资产文件”“科学对象”“图中节点实例”分开：同一对象可出现在多张图或多次出现，仍共享资产 id、样式令牌和渲染令牌。`restyle` 保留原科学内容；`replace` 以替换源和案例明示变化为准；`add` 的科学内容仅来自案例，两者均继承已确认的视觉系统。

## 好效果

2026-12-11 在本地使用 Python 3 执行：

```bash
python3 outputs/v5/submission/scripts/selftest.py --work "$PWD/work/v5-test-results"
```

实际结果为 `ok: true`、`model_calls: 0`、`positive_figures: 3`、22 项测试全部通过。正向系列含重绘统一、替换、新增三张画稿，130 项结构/配置/契约检查全部通过，其中 30 项为样式令牌绑定目标（v5 新增 12 项：标题字号 3、注释字号 3、背景色 3、版心边距 3）。故障注入均按预期被检出：保护文本改变、节点丢失、边反向、PNG 缺失、样式令牌错误、映射节点数不一致、`result.json` 必需字段删除；另有未加本地合成许可时拒绝合成生成记录的测试。

样式绑定新增 12 项实测：三张示例图零误报（30 个绑定目标）；把标签 `font-size` 15→13.5、主图形 `stroke-width` 2→1.6、边色→`#000000` 后 `--check` 返回 1 且恰好 3 条阻断，`qa.py` 也只失败同样 3 项；`--apply` 恰好 3 条可审计变更，把文件逐字节还原为源样例，连跑第二次变更日志为空且 SHA-256 不变；组外未标注文字的字号偏差只进 advisory、`qa.ok` 仍为 true；`url(#grad)` 记为 exemption 且不崩；内联 `display:none` 被拒绝并返回 2；`strokes.color` 指向不存在的调色板键时 `validate_config.py` 报错，缺省时回落到 palette 的 `accent`。v5 扩展项：标题 `font-size`、注释 `font-size`、背景 `fill` 各注入一处后 `--check` 恰好 3 条阻断、`--apply` 恰好 3 条变更并逐字节还原；把一个顶层分组的可见内容移到左边距 0（margin 32）后 `--check` 检出 1 条 margin 阻断，`--apply` 写入 `translate(32, 0)` 整组平移，间距恢复到 32、组内元素相对坐标不变，第二次 `--apply` 零改动且 SHA-256 相同；缺失 `layout.margin`、缺失 `layout.background`、`layout.background` 不可解析三种 style 均通过校验、跳过该绑定并记 exemption，`qa.ok` 保持 true；两轮 `--apply` 前后三张示例图全部 `<text>` 字符内容逐一相同。结果保存在题目目录 `work/v5-test-results/summary.json`、`positive-qa-pass.json` 和各命令日志。

未使用公开隐藏案例，未调用生图模型，未进行视觉质量或科学正确性的模型基准评分，也未声称 PNG 与模型输出语义等价。本地 PNG 只是测试解析器用的临时合成图，未放入提交包。当前自动检查不能判断科学陈述是否真正正确、素材是否语义恰当、图像是否美观，也不能完整计算 CSS、检测所有重叠或验证字体渲染；这些由 Harness Agent 对最终 PNG 逐图复核。内部 schema 校验器只实现随包 schema 所需子集，复杂案例的特殊 `output_contract` 字段可能仍需 Agent 显式映射。
