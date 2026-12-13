# SUBMISSION

## 好任务

结果页生成既有“主张脱离原文”的风险，也有“论文某部分存在但汇报未覆盖、或原文本就缺失却未说明”的可见性缺口。前者需要页级证据与图片字节硬校验，后者需要清晰清单和警告，但不应因覆盖不足把已经正确、可编辑的 PPTX 整体拒绝。局部编辑还必须同时保留证据、来源图片和非目标页。

本版从 v1 冠军完整产物复制开发。任务给定的历史结果为：v1 `attempt158519` = **67.6667**，v2 `attempt159330` = **65.6667**。本版不沿用 v2 的覆盖硬门，也不把分数回退归因于任何未经官方确认的原因。

## 好作品

- **保留 v1 硬门**：`deck_plan.py` 继续核对原文页和精确引文、数字单位、图号、因果范围；真实 `figure_manifest.json` 与 `evidence_index.figure_assets` 的 `figure_id/path/sha256` 列表必须一致，并重算实际图片 SHA-256。
- **新增唯一变量**：`paper_coverage.py` 为 question/method/result/limitation 生成非阻断清单，记录 `source_present` 及依据、来源页、完整来源证据卡、审阅页、对应幻灯片、已覆盖证据和未覆盖证据 ID，同时输出 `paper_coverage.json` 与可读 `paper_coverage.md`。
- **非阻断语义**：原文确实存在但未覆盖时标 `partial` 并发出 `paper_section_uncovered`；经实际来源审阅确认缺失时标 `limited`、记录审阅页和理由且不补造页面；未核实或声明异常只警告。覆盖诊断不进入 v1 `errors`，`blocking=false`，不会单独删除 PPTX 或使核心交付 `failed`。
- **完整交付保持**：`build_deck.py` 仍生成可编辑稿、备注、证据卡和版本；`edit_deck.py` 仍采用候选稿优先、目标页局部文本/备注编辑、证据保留和非目标语义对象比较，并在接受版中同步覆盖清单；`render_deck.py` 仍由 LibreOffice/PyMuPDF 产生真实 PDF/PNG；`build_result.py` 将覆盖文件纳入真实输出和限制说明。
- **文档与入口**：`README.md`、`SKILL.md`、`CHANGELOG.md` 和模板/示例说明四部分声明格式及状态边界；`preflight.py` 仍是唯一共享 preflight-smoke/包审计入口。计划 tag 为 `evidence-guided-academic-slides-v1.2.0`，未执行 Git 或发布。

## 好效果

`work/run_selftest_v3.py` 实际运行 **7/7 通过、0 失败**，全部为本地合成输入而非官方案例：

1. 四部分完整：均 `covered`，来源页/证据/幻灯片齐全；真实生成 4 页 PPTX、4 页 PDF、4 张 1440×810 PNG，动态结果 `success`。
2. 真实缺失 limitation：使用重新生成且确实不含限制陈述的两页 PDF，限制项 `limited`，只交付问题/方法/结果 3 页；PPTX/PDF/PNG 保留，最终 `partial`。
3. 原文存在但未覆盖 limitation：保留源 PDF 的 EV5/EV6 而删除对应幻灯片，清单标 `partial`，准确列出未覆盖 EV5/EV6 并警告；3 页核心稿与真实渲染保留，最终 `partial`。
4. 覆盖声明畸形：仍通过 v1 核心校验并生成 PPTX，只记录非阻断警告。
5. p3 局部编辑：覆盖清单、EV3/EV4 和实际图片绑定不变，非目标页前后哈希一致；真实渲染 4 页，最终 `success`。
6. v1 负面对照：局部编辑移除证据仍失败且无接受版 PPTX；替换绑定图片字节仍报 `SHA-256 mismatch`；无依据改数字仍被拦截。
7. 共享 preflight `--smoke` 与包审计通过：**0 error，24 个 UTF-8 文本文件**。

已打开完整、真实缺部分、存在但未覆盖及局部编辑样例的结果页 PNG，未见明显图文重叠、裁切或图片拉伸。当前 trace **98/98 usable**（user 1 / assistant 56 / tool 41，全部 `reused:false`），Playground CLI 0.1.61 `trace validate` 通过。未 Git、未 dry-run、未平台提交。

这些检查只证明本地合成行为，不是官方固定三案、基础 Agent 对照、使用增益或平台分数；不预测本轮得分。
