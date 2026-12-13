# v4 假设卡：源几何优先的最小目标主题适配

## 1. 基线与次数

- challenge：`ppt-710fbc72`；ARMI：`ARMI:2611.000103v2`。
- 冠军：v1 attempt `158524` = **71.6667**。
- 回退：v2 attempt `159332` = **63.3333**；v3 attempt `159609` = **66**。配额 **3/5**，本轮不提交。
- v4 从 `outputs/v1/submission` 完整复制到 `outputs/v4/submission`；复制时 **18/18** 文件 SHA-256 一致。
- 不继承 v2 复杂对象 XML/OPC 改动，不继承 v3 字体、字号、颜色清除；不 Git、不提交。
- 计划 tag：`slide-template-layout-adapter-v1.3.0`。

## 2. 本轮唯一变量

**将 v1 的“按目标 placeholder 几何重新填入内容”替换为“源几何优先的最小目标 layout/master/theme 关联”。**

每页已有对象的坐标、尺寸、z-order、内容和直接格式全部保留；只关联真实目标 layout/master/theme、使用目标背景继承，并确认一对一兼容 placeholder。源 placeholder 在切换继承前固化其解析后的源 EMU 几何，避免跳到目标槽位。输出沿用源页面画布，防止目标页宽差异触发隐式缩放。

映射不确定时，不猜测、不伪造 placeholder：保留源对象几何/内容/直接格式，转为可编辑本地对象并记录 `placeholder_mapping_unconfirmed`，状态为 `partial`。

## 3. 固定不变的算法与交付

- `map_deck.py`、`render_deck.py`、`discover_case.py`、`contract.py`、`preflight.py` 与 v1 字节一致。
- 冠军的内容/数字/备注/图片哈希检查、原生图片比例 QA、复杂对象关系复制辅助函数、动态契约和失败清理继续使用。
- 不做科研叙事生成、图表重绘、自动主题设计、源内容重排、文本自动缩字、图片重新定位或批量直接格式清除。
- 仍需真实整册 PDF/PNG、逐页检查、动态 `result.json`、trace validate 和共享 preflight。

## 4. 对应评分点与可检验假设

对应实际效果与可靠体验：减少目标槽位重排对源科学内容的损伤，同时让主题继承关系真实可查。

**假设**：若源对象坐标、尺寸、层级和直接格式不变，则适配前后的内容布局不会因目标 placeholder 几何而跳动；同时真实 layout/master/theme 链和目标背景仍能提供最低必要模板适配。

本地判据：

1. 6 页每页、每对象（含 group 递归）`left/top/width/height` 在保存重开后与源完全一致，容差 **0 EMU**；顶层 shape ID 顺序一致。
2. 页面关联到目标真实 layout/master/theme；背景来自目标 layout/master；源/输出画布 EMU 相同。
3. 段落、表格单元格、数字 token、逐页备注和图片 SHA-256 保持；源直接 Arial/红色和粗体不被 v3 式规范化。
4. 6 页含文本、3×3 表格和 PNG 的真实 LibreOffice 渲染成功，逐页打开检查。
5. 删除目标正文 placeholder 后，源正文保留为本地对象并出现显式 exception，不改变几何。
6. 注入 +12345 EMU 位移或修改数字文本必须触发核心失败并清理接受态 PPTX。

## 5. 主要风险与回滚

| 风险 | 观察与处理 |
|---|---|
| 源已有溢出/遮挡被保留 | 逐页记录，必要时渲染源对照；不通过自动缩字或移动掩盖 |
| 目标模板页尺寸不同 | 输出使用源画布；记录源/输出 EMU，禁止缩放对象 |
| placeholder 继承改变几何 | 切换继承前固化源 `xfrm`；保存重开 0 EMU 检查 |
| 映射不确定 | 本地对象 + exception + `partial`，内容/几何不动 |
| 复杂关系复制失败 | 沿用 v1 显式失败边界，不引入 v2 复杂对象实现 |
| 严格原生图片比例 QA 拒绝源已有裁切/拉伸 | 保持冠军安全门并如实报告，不在 v4 额外放宽 |

任一核心几何、z-order、内容、备注、图片哈希或继承检查失败，v4 不作为候选；回滚到 `outputs/v1/submission`。本地测试不预测平台得分。
