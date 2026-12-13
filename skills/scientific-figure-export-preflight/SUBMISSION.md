# SUBMISSION

## 好任务

本 Skill 面向“科研图稿由实际输入生成、按技术规范导出并检查真实文件”：输入为技术要求 JSON 与提供 `make_figure()` 的 matplotlib 脚本；案例声明 `data_file` 时同时保留并哈希该原始数据。输出为同一 Figure 生成的可编辑 SVG 与指定 TIFF/PDF/EPS、可选派生统计、`preflight.json` 和满足案例动态契约且含真实哈希链的 `result.json`。它解决只有导出检查却无法证明图由输入推导，以及尺寸、DPI、色彩、压缩、字体、透明度、线宽、文件大小或报告实测不符的问题。Skill 不用示例替换真实案例，不虚构科学数据，也不通过修改元数据冒充质量。

## 好作品

`export_artwork.py` 保持固定三参数入口，加载实际 `make_figure()`，逐字节快照声明的数据文件，保存脚本提供的 `figure.derived_statistics`，从同一 Figure 生成文本可编辑 SVG 和目标格式；`scripts/lineage.py` 实测输入/产物字节数与 SHA-256，写 `run_manifest.json` 和有序 `lineage`；`scripts/preflight.py` 保留 v1 TIFF/PDF/EPS 独立探针和真实渲染，并统一提供包审计与 `--smoke`；`scripts/build_result.py` 保留动态 `output_contract`，把真实 `artifacts/inputs/lineage` 合并进结果。`examples/raw_data.csv` 是 24 行合成代表性实现数据，示例脚本计算 8 组均值、样本 SD 和 SEM 并映射全部原始点及误差线，不冒称实验结果。

## 好效果

v2 本地聚焦自验 **12/12 通过**：代表性格式 TIFF/PDF/EPS 均真实生成并达到各自 `all_pass=true`；同时保留 RGBA、文件超限、缺 `make_figure()`、EPS 渲染器缺失诚实失败、动态结果字段、包审计与二进制拒收回归。改变一个原始输入值后，派生均值由 3.1 变为 3.4333333333333336，SVG 字节随之改变，排除了无关预生成图。

TIFF 主案例由独立脚本复算和读取：**25/25 检查通过**，24 个原始点、8 个均值点、8 段 SEM 误差线全部匹配；均值、样本 SD、SEM 和误差线端点最大绝对误差均为 **0.0**。SVG 实测含 **17 个 text、36 个 path、0 个嵌入 image**；TIFF 为 **1920×1080 px、300×300 DPI、RGB、Compression tag 5 (LZW)、6.4×3.6 in**。result 中 **7 个产物记录及全部输入哈希均与当前文件一致**。共享 preflight 为 **5/5 smoke、0 error**；当前 trace **62/62 usable**，Playground CLI **0.1.61** `trace validate` 为 `valid=true`，详见 `work/v2-验证记录.md`。

本地合成验证不是官方隐藏案例、外部软件全面兼容或平台分数。EPS 无 Ghostscript 时仍只做结构预检；哈希证明字节身份，不证明科学意义。本轮未执行 Git、未发布计划 tag、未提交，官方配额仍为 1/5。
