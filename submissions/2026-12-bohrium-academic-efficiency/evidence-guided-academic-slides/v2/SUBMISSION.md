# Submission: evidence-guided-academic-slides v1.1.0

## 好任务

论文汇报不能只把结果页做“有引用”：问题、方法、结果和限制中任何实际提供的部分被静默漏掉，都会改变读者对研究的理解；但原文没有的部分也不能为了凑齐结构而编造。本版本只处理这一覆盖问题，并保留 v1 的页级事实主张、图片字节和局部编辑约束。

## 好作品

`deck_plan.json` 必须显式声明四类 `paper_coverage`。`covered` 精确绑定该部分全部页面及其原文证据；`limited` 记录真实来源范围理由，页面和证据列表均为空。`deck_plan.py` 拒绝缺声明、页/证据脱钩和 limited 偷带内容，同时继续核对原文引句、数字单位、图号、因果范围与图片 SHA-256。`build_deck.py` 将覆盖状态写入 `evidence_map.json/.md` 和构建报告。`edit_deck.py` 的局部编辑算法不变，仅同步 v2 覆盖元数据；候选稿仍须证据与非目标页检查通过后才提升。真实渲染、动态契约和共享 preflight 入口保持原样。

基线为 v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，attempt `158519`，**67.6667**，无分项摘要；本记录不声称官方扣分原因。版本定位：`evidence-guided-academic-slides-v1.1.0`。

## 好效果（仅本地合成验证）

`work/run_selftest_v2.py` **7/7 通过**：四部分完整覆盖；无限制原文的三页稿明确 `limited/partial` 且不生成限制页/卡；缺声明、detached evidence、伪 limited 均拒绝；局部编辑保持四部分覆盖、EV3/EV4、图片绑定和非目标页哈希；证据移除与替换图片字节均拒绝；共享 preflight 通过。

- 完整样例：4 页可编辑 PPTX **62,034 bytes**，SHA-256 `436910e8ef63a6cf5e86af34139daa6515ced39be3749aa5f762e3c71576f9e0`；4 页 PDF **86,946 bytes**，SHA-256 `ebfa0733ac47cac881009a6e68b1004670c085c3f9dc546da012b3937466e8b7`；4 张 1440×810 PNG，结果 `success`。
- 缺失限制样例：3 页 PPTX/PDF/PNG，PPTX **60,046 bytes**，PDF **83,924 bytes**；没有限制页或 EV5/EV6，结果 `partial`。
- 局部编辑：4 页 PPTX **62,041 bytes**，PDF **86,943 bytes**；覆盖与原证据卡一致，非目标页哈希一致，真实渲染后 `success`。
- LibreOffice 26.2.4.2 实际导出，PyMuPDF 生成 PNG；打开完整 4/4 页及编辑结果页，未见明显图文重叠、裁切或图片拉伸。

当前 trace **84/84 usable**（user 1 / assistant 49 / tool 34，全部 `reused:false`），Playground CLI 0.1.61 `trace validate` 通过。共享 preflight：**0 error，23 个文本文件，126421 bytes**。未 Git、未 dry-run、未平台提交。

这些结果只证明本地合成行为，不是官方固定三案、基础 Agent 对照或分数外推。四部分“缺失”仍须来源审阅，词法门不自动证明论文没有某部分。
