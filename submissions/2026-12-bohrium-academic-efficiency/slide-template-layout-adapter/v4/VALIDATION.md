# v4 验证记录：源几何优先的最小目标主题适配

日期：2026-12-13。对象：`outputs/v4/submission`；tag `slide-template-layout-adapter-v1.3.0`。

v4 从冠军 v1 `outputs/v1/submission` 完整复制，复制时 **18/18 文件 SHA-256 一致**。v1 attempt `158524` = **71.6667**；v2 attempt `159332` = **63.3333**；v3 attempt `159609` = **66**，两者均回退，配额 **3/5**。无官方分项摘要，不推断官方扣分原因。v4 未 Git、未 dry-run、未平台提交，不预测新分数。

## 1. 唯一变量与代码边界

仅将 v1 按目标 placeholder 几何重新填入内容的执行路径，替换为源几何优先的真实目标 layout/master/theme/background 关联：

- 输出沿用源画布；每个源对象按原 z-order 深复制，不运行 v1 的 `fit_text`、目标槽位重排或图片 `contain`。
- 安全 placeholder 一对一映射前固化源 `xfrm`；直接字体、字号、颜色、粗体等不清除。
- 无兼容目标 placeholder 时保留为可编辑本地对象，记录 `placeholder_mapping_unconfirmed`，核心内容/几何仍可保留，但模板适配为 `partial`。
- 保存重开后逐对象检查 `left/top/width/height`，容差 **0 EMU**，含 group 递归；顶层 shape ID 顺序必须一致。

`work/v4-selftest-result.json` 证明以下 v1 文件字节不变：

- `map_deck.py`：`f31febe125721ed79967e2674226e224c2815735aa7d1c124538112b6dd1ac53`。
- `render_deck.py`：`1dafa916b6778caba412026cbffbce38e22c1f79be28364694193cfe003ad729`。
- `discover_case.py`：`058725db35148ec3bca33b79ca06ad63213277c5c196d7d84a4bca529983eae9`。
- `contract.py`：`aa9fc7f258a51c4112621f1a1738e8834572b143c8127d943366f58ecd5f3180`。
- `preflight.py`：`892682cf991e629084504f2cb14ba51322b73d3ec2d680975bf1baba99b01106`。

`clone_related_shape`、`contain`、`fit_text`、`picture_aspect_check` 的 v1/v4 AST SHA-256 均分别一致；`normalize_text_formatting` 不存在，未继承 v3 字体颜色规范化。复杂对象辅助函数未继承 v2 改动。

## 2. 聚焦自验

最终命令：`python -B work/run_selftest_v4.py`。机器结果：`work/v4-selftest-result.json`，**6/6 通过，0 失败**。全部为本地授权合成样例，不是官方三案。

1. **6 页图/表/文本正例**：6 页共 **15 个源对象**，每页源/输出对象数分别为 2/2/3/3/2/3；所有几何检查 `mismatches=[]`、`tolerance_emu=0`，6/6 z-order 一致。第 3 页 3×3 表格单元格和数字一致，第 4 页图片 SHA-256 一致，6 页备注逐字一致。直接 Arial/`B41E1E` 红色和粗体保留。
2. **真实主题关联**：6/6 `slide → layout → master → theme` 通过；目标 theme 为 `/ppt/theme/theme1.xml`，背景均为 `target_layout_master`。源/输出画布均为 **9144000×6858000 EMU**；目标原宽不同，但未触发对象缩放。
3. **不确定映射例外**：移除目标正文/object placeholders 后，5 个源正文 placeholder 保留几何和直接格式，转为本地对象；`exception_count=5`、`template_compliance=partial`，内容和 z-order 仍通过。
4. **几何反例**：注入 `+12345 EMU` 位移后，`source_geometry_ok=false`、核心 `failed`，最终/临时 PPTX 清理，源 SHA-256 不变。
5. **内容反例**：把首段改为 `999.9%` 后，几何仍通过但 `scientific_content_unchanged=false`、数字 token 不等、核心 `failed`，接受态 PPTX 清理。
6. **共享 smoke**：最终 preflight 通过；同时验证 v1 映射/渲染/合同等代码不变性。

正例 `adaptation_report.json` 总字段：`ok=true`、`status=passed`、`source_geometry_ok=true`、`z_order_ok=true`、`inheritance_chain_ok=true`、`placeholder_map_ok=true`、`scientific_content_unchanged=true`、`shape_bounds_ok=true`、`aspect_ratio_ok=true`、`exception_count=0`。为避免把“未运行溢出自检”误写为“零溢出”，报告使用 `overflow_count=null`、`overflow_status=not_evaluated_source_geometry_preserved`；实际看图边界见下节。图片原生 **1000×560**，显示比例相对误差 `7.621000056801108e-08`，四个 crop 均为 0。

## 3. 真实产物与逐页检查

最终正例目录：`work/selftest-v4/geometry-positive/output`。

| 产物 | 实际结果 |
|---|---|
| 源 PPTX | SHA-256 `a789a8251de9b70e9cf889ae01e265f59b2730d3e14bb32213028e62763d493d` |
| 目标模板 | SHA-256 `fa8d62a506795a4a009c462a4b0012930927ac69d8a2d4e3db4b385b92631e28` |
| 输出 PPTX | 6 页，**52,019 bytes**；SHA-256 `d970eadc93e4a8b41d6efff2045ad798e9481202d03e3b22eb8c278e8c032deb` |
| PDF | LibreOffice **26.2.4.2** 实际导出 6 页，**100,380 bytes**；SHA-256 `ba4f461af7909d0f910ce96c252d912d8e4af7f7969d5a6e01c7fddc1459f38f` |
| PNG | 6 张均 **1080×810**、nonblank；依次 **35,272 / 49,388 / 55,484 / 37,814 / 49,311 / 53,026 bytes** |
| 图片内容哈希 | 源/输出均为 `4f243fec91f8f23d3618795dcd81a532d7de5d7abf45b8860d69ec40d3514a93` |
| result | `status=success`；version `v1.3.0`；tag 正确；6 个 preview；动态字段 `custom_required_field=synthetic-v4` |

已实际逐页打开 `slide-01.png` 至 `slide-06.png`，外部观察存于 `work/v4-visual-review.json`：

1. 封面标题/副标题、目标顶条/浅色背景/继承页脚可见，未见新增裁切或遮挡。
2. 标题和三段正文可见，源粗体/红色直接格式保留，未见新增裁切或遮挡。
3. 3×3 表格和数值清晰可见；长标题顶部裁切。另执行 `python -B outputs/v4/submission/scripts/render_deck.py --pptx work/selftest-v4/geometry-positive/input/source_deck.pptx --output-dir work/selftest-v4/source-render --expected-pages 6` 并打开源第 3 页，确认**源渲染存在同样裁切**。v4 按唯一变量保留，不通过缩字/移动掩盖。
4. 标题、图注/来源/不确定性和图片可见，图片比例未见异常。
5. 方法/来源/不确定性文本可见，未见新增裁切或遮挡。
6. 末页标题/正文可见；源本地 `page 6/6` 页脚与目标继承页脚分开、可读。

此处只记录 LibreOffice 图像观察，不推断 PowerPoint 完全相同。`result.json` 的技术 `success` 不表示视觉缺陷不存在；源第 3 页溢出已在限制与外部看图记录中披露。

## 4. Trace 与最终包审计

- 当前 trace：`work/traces/v4.jsonl`。
- 实际 CLI：WSL Ubuntu-24.04 中 `playground --version && playground trace validate --trace /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-学术汇报-学术PPT模板与格式适配/work/traces/v4.jsonl`。
- CLI **0.1.61** 返回：`jsonl_events=50`、`usable_events=50`、`valid=true`。角色 user 1 / assistant 31 / tool 18；**50/50 `reused:false`**。记录：`work/trace-validate-v4.json`。
- 最终共享命令由自验执行：`python -B outputs/v4/submission/scripts/preflight.py --package outputs/v4/submission --smoke --report work/preflight-v4.json`。
- `work/preflight-v4.json`：**0 error / 0 warning，19 files，131,085 bytes**。
- `GITHUB_URL.txt` 第一行已更新为 `https://github.com/SPYfighting/academic-skills-in-development/tree/slide-template-layout-adapter-v1.3.0/skills/slide-template-layout-adapter`，第二行 `SKILL.md`。这是预计 tag 定位；本轮不 Git、不推送，未声称匿名 HTTP 200。

## 5. 边界与未执行事项

源几何和直接格式保留意味着源溢出、重叠或非目标字体也可能保留；不声称绝对主题视觉一致。目标主题只作用于实际继承属性，直接源格式优先。复杂 OLE/SmartArt/animation/chart 仍受冠军关系复制边界限制。严格原生图片比例 QA 未放宽。

未运行官方固定三案、基础 Agent 对照或平台 dry-run；未提交、未消耗第 4 次配额；未执行任何 Git 写操作。本地合成结果不能证明官方提升。
