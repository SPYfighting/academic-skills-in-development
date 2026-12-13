# v3 验证记录：非阻断论文部分覆盖清单

日期：2026-12-13。对象：`outputs/v3/submission`；tag `evidence-guided-academic-slides-v1.2.0`。

基线来自 `outputs/v1/submission` 的完整 23 文件复制；任务给定 v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`。历史结果仅按任务记录：v1 `attempt158519` = **67.6667**，v2 `attempt159330` = **65.6667**。不推断官方扣分原因，不预测 v3 分数。未运行官方固定三案，未 Git、未 dry-run、未平台提交。

## 实现范围

唯一变量为 question/method/result/limitation 的非阻断覆盖清单。`paper_coverage.json/.md` 记录原文存在性及依据、来源页、来源证据、审阅页、幻灯片页码/ID、已覆盖与未覆盖证据。缺失原文部分标 `limited`；存在但未覆盖标 `partial + paper_section_uncovered`；未核实或声明异常仅警告。覆盖诊断不进入 v1 `errors`，`blocking=false`，不会单独使核心交付失败。

v1 `validate_plan` 与 `validate_figure_manifest` 的 AST 与 v1 完全一致；`render_deck.py` 与 v1 字节一致；模板函数 `_fill_slide/_layout_for/_fit_source_picture/_capture_template_styles` 及局部编辑定位/签名函数 AST 一致。新增接线只生成清单、警告和结果链接。

## 聚焦自验

实际命令：`python work/run_selftest_v3.py`。机器摘要：`work/selftest-v3-summary.json`，**7/7 通过，0 失败**，全部为本地合成输入。

1. **完整覆盖**：四部分均 `covered`，来源页/证据/幻灯片齐全；真实 PPTX/PDF/PNG，动态结果 `success`，无限制项。
2. **真实缺部分**：重新生成确实不含限制陈述的两页 PDF；limitation 为 `limited`，来源证据为空、审阅页为 p1/p2；保留 3 页 PPTX 和真实渲染，最终 `partial`。
3. **存在但未覆盖**：源 PDF 与 EV5/EV6 保留，只移除 limitation 幻灯片；清单标 `partial`，`uncovered_source_evidence_ids=[EV5,EV6]`，核心校验 `ok=true`，PPTX 保留并渲染，最终 `partial`。
4. **声明畸形非阻断**：`paper_coverage` 故意设为字符串，独立校验退出 0、`errors=[]`，构建退出 0 且 PPTX 存在，仅产生警告。
5. **局部编辑不脱钩**：p3 文字/备注编辑后，覆盖清单、EV3/EV4、图片绑定均相同；`evidence_preserved=true`、`non_target_unchanged=true`，非目标 SHA-256 前后均为 `7e7efd076418f99ebb1bba2a12cc307b2b6079d470b6159e5d3262c6235c933e`；真实渲染后 `success`。
6. **v1 负面对照**：局部编辑移除证据仍退出 1 且无接受版 PPTX；替换图片字节仍报 `SHA-256 mismatch`；25 改成 30 percent 仍被原数字门拦截。
7. **共享 preflight**：包审计与 smoke 全部通过。

## 真实产物

LibreOffice **26.2.4.2** 实际导出 PDF，PyMuPDF 生成 PNG；PPTX 由 `python-pptx` 重新打开检查页数/备注，PNG 由 Pillow 打开校验，渲染报告逐页非空。

| 样例与目录 | PPTX | PDF | PNG | 最终状态 |
|---|---|---|---|---|
| 完整：`work/selftest-v3/complete/output` | 4 页，62,034 bytes；SHA-256 `e9baf5ca899b964b771881414e48431825ef56cd36e398b6d83d4235d555ec48` | 4 页，86,946 bytes；SHA-256 `17ccc3b372ec84a0ed1e14bace92c924ab1e2b1e8ad3a2506dae533bac59ba8f` | 4 张 1440×810；33,938 / 27,293 / 50,124 / 27,230 bytes | `success` |
| 真实缺部分：`work/selftest-v3/limited/output` | 3 页，60,046 bytes；SHA-256 `511f9a60d1095ba1ef6f74fee69bc229ef96a817373c4c137ee8f1c1ee277573` | 3 页，83,924 bytes；SHA-256 `467ffc355f5d3a6a6317c927c1a79fc4521442531d7a3c95ccba612fe5b6942d` | 3 张 1440×810；33,938 / 27,293 / 50,124 bytes | `partial` |
| 存在未覆盖：`work/selftest-v3/uncovered/output` | 3 页，60,046 bytes；SHA-256 `ef842cf6adb525e1224de7c79380a97edb0034804c970ad928d422dce6d1d77b` | 3 页，83,924 bytes；SHA-256 `96968856b06a8c9c70bd7d40220cf35e899cfccef53667465dfdb81bce4a1d68` | 3 张 1440×810；33,938 / 27,293 / 50,124 bytes | `partial` |
| 局部编辑：`work/selftest-v3/local-edit/edited-output` | 4 页，62,041 bytes；SHA-256 `55f251544e8beddf762cbca307476b9d85767a7bf14cd82f8f8e63b3ae7e777d` | 4 页，86,943 bytes；SHA-256 `ada0d1350628d7addcdf3132be3457902b6139c37e56771eabe34eb5c770ac25` | 4 张 1440×810；33,938 / 27,293 / 55,715 / 27,230 bytes | `success` |

已打开上述四案的 result 页 PNG（各案第 3 页）；未见明显图文重叠、裁切或图片拉伸。这是本轮仅有的一次聚焦看图，不追加多轮审核。

## Trace 与包体

- 当前 trace：`work/traces/v3.jsonl`。
- 实际成功命令：`wsl -d Ubuntu-24.04 -- bash -lc 'playground trace validate --trace "/mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-学术汇报-学术PPT生成与编辑/work/traces/v3.jsonl"'`。
- CLI **0.1.61** 返回 `format=jsonl`、`jsonl_events=98`、`usable_events=98`、`valid=true`；脚本另核对角色 user 1 / assistant 56 / tool 41，**98/98 `reused:false`**。机器记录：`work/trace-validate-v3.json`。
- 最终共享 preflight：`work/preflight-v3.json`，**0 error**，smoke 6/6 true；**24 个 UTF-8 文本文件，136,205 bytes**。无符号链接、缓存、二进制答案层或凭证。
- `GITHUB_URL.txt` 已更新为 v1.2.0 计划 tag 链接；未 Git、未发布、未匿名访问验证。

## 边界

`source_present:false` 是 Agent 在实际来源审阅后的显式声明，词法未命中不证明原文缺部分；复杂科研语义、OCR、跨页表格和 PowerPoint 原生渲染未认证。本地合成测试不能外推官方三案表现或平台分数。
