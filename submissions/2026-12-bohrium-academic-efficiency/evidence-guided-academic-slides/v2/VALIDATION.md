# v2 验证记录：学术 PPT 生成与编辑

日期：2026-12-13。对象：`outputs/v2/submission`；tag `evidence-guided-academic-slides-v1.1.0`。基线 v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，attempt `158519` = **67.6667**，无分项摘要。未运行官方固定三案，不推断官方扣分原因或新分数；未 Git、未 dry-run、未平台提交。

## 改动与聚焦自验

唯一变量为四部分 `paper_coverage`：问题/方法/结果/限制逐项 `covered` 或 `limited`。`covered` 精确绑定本部分全部页面及原文证据；`limited` 必须有真实理由且无页面/证据。保留 v1 渲染、模板继承、图片字节绑定和局部编辑算法。

实际命令：`python -B work/run_selftest_v2.py`。最终 `work/selftest-v2-summary.json`：**7/7 通过，0 失败**，全部本地合成。

1. 四部分完整覆盖：四页证据卡、页面角色、覆盖状态齐全，真实 PPTX/PDF/PNG，动态结果 `success`。
2. 自制无限制陈述的两页 PDF：只生成问题/方法/结果三页，限制为 `limited`，无 EV5/EV6 或限制页，结果 `partial`。
3. 缺覆盖声明、覆盖证据脱钩、伪 limited 均拒绝。
4. p3 局部编辑：`paper_coverage`、EV3/EV4、图片绑定保持，非目标页哈希一致，真实渲染后 `success`。
5. 局部编辑移除证据：失败且无接受版 PPTX。
6. 替换绑定图片字节：`SHA-256 mismatch`，不生成 PPTX。
7. 共享 preflight `--smoke` 与包审计通过。

## 真实产物与看图

| 样例 | PPTX | PDF | PNG / 状态 |
|---|---|---|---|
| `work/selftest-v2/complete/output` | 4 页，**62,034 bytes**；SHA-256 `436910e8ef63a6cf5e86af34139daa6515ced39be3749aa5f762e3c71576f9e0` | 4 页，**86,946 bytes**；SHA-256 `ebfa0733ac47cac881009a6e68b1004670c085c3f9dc546da012b3937466e8b7` | 4 张 1440×810，33,938 / 27,293 / 50,124 / 27,230 bytes；`success` |
| `work/selftest-v2/limited/output` | 3 页，**60,046 bytes**；SHA-256 `30352023880778a863109bc211d3b0086196010f546db3b42c67501a293dd0e5` | 3 页，**83,924 bytes**；SHA-256 `8588033818d3fa7141e65124dcf3cd5b24014c69094c0c9d2b36506653090371` | 3 张非空 PNG；`partial` |
| `work/selftest-v2/local-edit/edited-output` | 4 页，**62,041 bytes**；SHA-256 `8f3699a0a16c7f67eb26b46c5f0ba4d308fbb2a15f6861c9a51f7877a030c967` | 4 页，**86,943 bytes**；SHA-256 `4e851c65772f1ad7c93a44608ad9caf8b972d71b9c2b468a65f25297bb04628a` | 4 张非空 PNG；`success` |

LibreOffice **26.2.4.2** 实际导出 PDF，PyMuPDF 生成 PNG。已打开完整 4/4 页和局部编辑后第 3 页；未见明显图文重叠、裁切或图片拉伸。限制样例完成程序页数/非空检查，其页面与完整样例前三页相同，未另作额外一轮审核。

## Trace 与包体

- 当前 trace：`work/traces/v2.jsonl`。
- 实际 CLI：`playground trace validate`（WSL Ubuntu-24.04，CLI **0.1.61**）；结果 **84/84 usable，valid=true**，角色 user 1 / assistant 49 / tool 34，84/84 `reused:false`。机器记录：`work/trace-validate-v2.json`。
- 共享 preflight：`work/preflight-v2.json`，**0 error**，smoke 6/6 true。
- 包体：**23 个 UTF-8 文本文件，126,421 bytes**；单文件/总量限制通过，无二进制答案层、符号链接、缓存或凭证。`GITHUB_URL.txt` 已改为 v1.1.0 计划 tag，但未 Git/发布/匿名验证。

边界：四部分缺失由来源审阅声明，词法门不证明论文没有某部分；复杂科研语义、OCR、跨页表格和 PowerPoint 原生渲染未认证。
