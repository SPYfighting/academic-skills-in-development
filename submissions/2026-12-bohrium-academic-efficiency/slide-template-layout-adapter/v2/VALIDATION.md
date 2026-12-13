# v2 验证记录：学术 PPT 模板与格式适配

日期：2026-12-13。对象：`outputs/v2/submission`；tag `slide-template-layout-adapter-v1.1.0`。基线 v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，attempt `158524` = **71.6667**，无分项摘要。未运行官方固定三案，不推断官方扣分原因或新分数；未 Git、未 dry-run、未平台提交。

## 改动与聚焦自验

唯一变量为非 placeholder 复杂对象的 XML/关系保持。真实 layout/master/placeholder 算法不变。实现收敛到本轮实际合成柱状 chart：重开后仍为可编辑 chart，chart XML SHA-256 与每个直接关系目标（含嵌入工作簿字节）必须一致；失败/不一致显式 `partial`。OLE、SmartArt、媒体、动画及未遇到变体不声称无损。

实际命令：`python -B work/run_selftest_v2.py`。最终 `work/v2-selftest-result.json`：**5/5 通过，0 失败**，全部本地合成。

1. 正向 6 页：继承链、idx/type、文本/数字/图片 hash/备注、原生宽高比通过；第 5 页 chart XML 与工作簿关系字节一致，真实渲染，结果 `success`。
2. 反例注入 chart 关系复制故障：其余 6 页可编辑稿保留，无 chart 替代，`complex_objects_ok=false`，真实 6 页渲染，结果 `partial`。
3. 图片故意增宽 25%：原生比例 QA 核心失败，最终/临时 PPTX 清理。
4. wrong idx/type + 预置陈旧最终/候选稿：全部清理，源稿字节不变，失败结果不含陈旧 PPTX。
5. 共享 preflight `--smoke` 与包审计通过。

## 真实产物、chart 证据与看图

| 样例 | PPTX | PDF | PNG / 状态 |
|---|---|---|---|
| `work/selftest-v2/chart-positive/output` | 6 页，**57,372 bytes**；SHA-256 `192e2d8e9c2931bcda909448f30e9118997aff7850f99f4067993ff07efdc5ec` | 6 页，**83,940 bytes**；SHA-256 `b8bb9fac7cc21c79e3a8e0e7dd5a6f1fab1eaa0b67d9868e94e1ead579e49ef8` | 6 张 1440×810，31,481 / 47,583 / 54,477 / 47,073 / 55,193 / 44,468 bytes；`success` |
| `work/selftest-v2/chart-negative/output` | 6 页，**51,030 bytes**；SHA-256 `3a4d8a74a3ea1a5b868ece98faf1108c89fa7153f6e90b063c5edb3c44829059` | 6 页，**81,078 bytes**；SHA-256 `8c67a39ec1148d04e3e74f9e67ceab1520ae2b9cae5c898db09a1a6195677785` | 6 张非空 PNG；`partial` |

正向报告 `complex_object_checks[0]`：`status=preserved`、`editable_chart=true`、`xml_equal=true`、`relationships_equal=true`；源/输出 chart XML hash 相同，嵌入 `.xlsx` 字节 hash 集合相同。反例明确记录 `injected chart relationship-copy failure`，第 5 页无 chart 形状，不用图片替代。

LibreOffice **26.2.4.2** 实际导出 PDF，PyMuPDF 生成 PNG。已打开正向 6/6 页和反例第 5 页；最终正向 chart 位于正文下方，未见文字遮挡、越界或明显变形。首轮看图发现合成 chart 与正文重叠后，仅调整测试 fixture 的 chart 位置并重跑同一套自验，未改变映射/复制算法。

## Trace 与包体

- 当前 trace：`work/traces/v2.jsonl`。
- 实际 CLI：`playground trace validate`（WSL Ubuntu-24.04，CLI **0.1.61**）；结果 **52/52 usable，valid=true**，角色 user 1 / assistant 31 / tool 20，52/52 `reused:false`。机器记录：`work/trace-validate-v2.json`。
- 共享 preflight：`work/preflight-v2.json`，**0 error / 0 warning**。
- 包体：**18 个 UTF-8 文本文件，114,590 bytes**；单文件/总量限制通过，无二进制答案层、符号链接、缓存或凭证。`GITHUB_URL.txt` 已改为 v1.1.0 计划 tag，但未 Git/发布/匿名验证。

边界：指纹一致只覆盖该 chart 的 XML 与直接关系目标字节，不证明所有 PowerPoint 对象无损，也不证明 PowerPoint/LibreOffice 渲染完全一致；科研内容与复杂字体仍需人工复核。
