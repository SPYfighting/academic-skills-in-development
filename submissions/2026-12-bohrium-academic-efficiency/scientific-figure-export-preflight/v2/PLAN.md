# v2 假设卡：真实数据到图稿的可追溯端到端链

日期：2026-12-13（Asia/Shanghai）。状态：从 `outputs/v1/submission` 完整复制到 `outputs/v2/submission` 后实施；不执行 Git、不提交、不多轮审核。官方基线：attempt `156831`，最终 **0/100**，配额 **1/5**；摘要为 “The grader did not find a complete, genuinely-derived solution”。

## 已核实的 v1 缺口

1. `examples/plotting_example.py` 把 `[0,1,2,3]` 与 `[0,1,0.5,1.5]` 直接写进绘图调用，没有原始数据文件，也没有分组统计或误差线来源。
2. `export_artwork.py` 只调用 `make_figure()` 并导出目标 TIFF/PDF/EPS；不会从同一 Figure 生成可编辑 SVG，也不会保存派生统计或原始数据快照。
3. v1 `result.json` 只列文件名字符串，没有实际产物的字节数、SHA-256、输入脚本/原始数据哈希和逐级来源关系。
4. v1 的 10/10 自验覆盖格式、渲染、动态字段和包检查，但没有独立复算均值/SEM、核对数据点映射或验证 SVG 可编辑性。因此“导出检查通过”不等于“该图由所给输入真实推导”。
5. 官方摘要只支持“完整、真实推导方案缺失”这一总括判断；没有更细的官方分项扣分证据。上述代码缺口是本地可复现观察，不把推断写成官方逐项结论。

## 唯一实验变量

在保留 v1 的固定三参数入口、Matplotlib 原生导出、TIFF/PDF/EPS 实测探针和文本包 QA 的前提下，只增加：

**原始数据文件 → 作图脚本读取并计算统计 → 同一 Figure 生成可编辑 SVG 与目标 TIFF/PDF/EPS → result 引用真实文件、字节数和 SHA-256 的端到端链。**

新增 smoke 只用于检查该链和保留包门禁，不作为主要修复。正式隐藏案例仍由题面提供的 `make_figure()` 决定图元、映射和科学内容；不得用本示例图替代隐藏输入。示例数据是明确标注的合成代表性数值，不冒称实验测量或官方数据。

## 对应评分点

- “完整、真实推导方案”：证明目标图和可编辑源来自同一输入与同一 Figure，而非无关预生成图。
- S1/S3：继续沿用 v1 格式、物理尺寸、DPI、色彩、压缩、字体、矢量与渲染实测。
- S4：真实生成后再计算哈希和派生量；`required/measured/pass/all_pass` 仍来自成品读取。
- 平台结果契约：保留动态 `output_contract`，并增加可核验 `artifacts`、`inputs`、`lineage`。

## 预期与完成判据

- 一组 24 行、2 条件 × 4 时间 × 3 重复的代表性 CSV 被脚本实际读取，生成 8 组均值、样本标准差和 SEM（`sd/sqrt(n)`）。
- 同一 Figure 实际生成可编辑 SVG、TIFF/PDF/EPS 回归产物、`preflight.json` 和动态 `result.json`；TIFF 主案例为 6.4×3.6 in、300 DPI、RGB、LZW。
- 独立验证脚本不复用统计实现，复算 8 个均值与 SEM，直接检查 Figure 的原始点/均值/误差线映射，解析 SVG 文本与矢量图元，并重算 result 中所有产物哈希。
- v1 有效正反例仍通过；提交包保持纯文本，不含预生成结果；`work/traces/v2.jsonl` 通过当前 CLI `trace validate`；共享 `scripts/preflight.py --smoke` 写入 `work/preflight-v2.json` 且 0 error。

## 风险、回滚与下一基线

- 风险：案例无独立数据文件时只能记录脚本来源，不能虚构 raw-data 链；SVG 字体保持文本依赖查看环境字体；EPS 无 Ghostscript 时仍只能结构预检。
- 回滚条件：任何图元与复算值不符、SVG 不含可编辑文本/矢量、产物哈希不匹配、v1 格式测试回归或文本包出现二进制结果，均停止交付并回到 v1 代码定位。
- 若官方再次为 0：保留 v1/v2 本地证据，不用增加 QA 掩盖；下一版只能基于新评分证据选择一个变量。当前最佳官方基线仍是 v1（0 分），本轮不提交。
