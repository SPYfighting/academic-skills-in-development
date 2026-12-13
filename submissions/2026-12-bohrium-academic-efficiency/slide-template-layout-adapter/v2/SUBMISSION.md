# Submission: slide-template-layout-adapter v1.1.0

## 好任务

真实模板适配不能只迁移标题、正文和图片：非 placeholder chart 若被栅格化、丢关系或静默省略，页面看似完成但科研对象已不可编辑。本版本在 v1 真实母版/版式/占位符映射不变的条件下，只增加复杂对象的 XML 与关系保持及可核验降级。

## 好作品

`map_deck.py` 记录非 placeholder chart/OLE/SmartArt/媒体等实际遇到的复杂对象。`adapt_deck.py` 深拷贝辅助对象 XML 并重建 slide relationship；对本轮实际验证的 chart，保存重开后必须仍是可编辑 chart，且 chart XML SHA-256、直接关系 `rId`/类型、外部目标或内部目标 content type/字节 SHA-256 全部一致，嵌入工作簿因此也按字节核验。复制失败或核验不一致写入 `complex_object_checks`，保留其余可编辑整册并标 `partial`，不伪造图片/文字替代。原生图片宽高比、整册布局、陈旧稿清理与动态结果门保持。

基线为 v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，attempt `158524`，**71.6667**，无分项摘要；本记录不声称官方扣分原因。版本定位：`slide-template-layout-adapter-v1.1.0`。

## 好效果（仅本地合成验证）

`work/run_selftest_v2.py` **5/5 通过**：

1. 正向 6 页真实 chart：继承链、idx/type、文本/备注/图片 hash 与原生比例通过；chart XML 和嵌入工作簿关系字节完全一致，动态结果 `success`。
2. 反例注入 chart 关系复制故障：其余 6 页保留、无 chart 替代，`complex_objects_ok=false`，真实 6 页渲染后结果 `partial`。
3. 故意拉伸图片 25%：核心失败并清除最终/临时 PPTX。
4. wrong idx/type + 预置陈旧最终/候选稿：全部清理、源稿字节不变，失败结果不含陈旧 PPTX。
5. 共享 preflight/包审计通过。

正向 PPTX **57,372 bytes**，SHA-256 `192e2d8e9c2931bcda909448f30e9118997aff7850f99f4067993ff07efdc5ec`；PDF **83,940 bytes**，SHA-256 `b8bb9fac7cc21c79e3a8e0e7dd5a6f1fab1eaa0b67d9868e94e1ead579e49ef8`；6 张 1440×810 非空 PNG。反例 PPTX/PDF 为 **51,030 / 81,078 bytes**，同样真实 6 页。LibreOffice 26.2.4.2 实际导出，PyMuPDF 生成 PNG；打开正向 6/6 页及反例 chart 页，最终 chart 页未见文字遮挡或越界。

当前 trace **52/52 usable**（user 1 / assistant 31 / tool 20，全部 `reused:false`），Playground CLI 0.1.61 `trace validate` 通过。共享 preflight：**0 error，18 个文本文件，114590 bytes**。未 Git、未 dry-run、未平台提交。

验证范围只有一种真实合成柱状 chart。OLE、SmartArt、媒体、动画、外部链接、签名/加密对象及未遇到的 chart 变体不声称无损；LibreOffice 渲染也不代表 PowerPoint 完全一致。以上不是官方固定三案、基础 Agent 对照或分数外推。
