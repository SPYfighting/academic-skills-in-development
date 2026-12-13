# v4 验证记录：证据密度感知的页面视觉组织

日期：2026-12-13。对象：`outputs/v4/submission`；计划 tag：`evidence-guided-academic-slides-v1.3.0`。

## 基线与范围核对

- 已更正 `attempts.md`：v1 `attempt158519` = **67.6667**（冠军），v2 `attempt159330` = **65.6667**，v3 `attempt159608` = **62，final**；配额 **3/5**。不推断官方扣分原因。
- v4 直接从 `outputs/v1/submission` 复制，初始为 **23 个文件、117,983 bytes**；未从 v2/v3 分支。包内检索无 `paper_coverage`、v1.1.0 自有版本或 v1.2.0 覆盖清单接线（NOTICE/历史 CHANGELOG 中上游骨架 v1.1.0 来源标记不属于继承 v2）。
- 未执行 Git、未 dry-run、未平台提交、未匿名链接检查，未消耗新配额；没有官方固定三案成绩或分数预测。
- 实际改动为 `build_deck.py` 的三层密度布局、`edit_deck.py` 的目标页可见 claim/字号/颜色兼容同步，以及 tag 和说明文档。`deck_plan.py`、`discover_case.py`、`contract.py`、`build_result.py`、`render_deck.py` 均与 v1 字节一致。

## 实现行为

1. 以 claim 字数、bullets 字数/条数、显式换行和是否有真实图估计页面密度。
2. 原 `claim` 完整进入可编辑的核心结论带；原 `bullets` 全部保留在关键数值/要点区；长证据 quote 只留在证据卡，不堆叠到可见页面。
3. 有图短文本页将内容宽度的 **45%** 分给真实支持图；文字密度增加时将宽度向正文倾斜。图片等比包含，crop 均为 0，不重绘、不替换。
4. 标题、结论和正文按可用几何选择字号，不改写或截断文本来“适配”。`deck_build_report.json` 记录逐页密度、字号和图区边界。
5. 局部编辑只同步目标页 claim/正文/标题及其字号和颜色；v1 的证据保留、候选先写、非目标语义对象比较、版本追加与失败清理保持原语义。

## 一次聚焦自验

实际命令：

```powershell
python work/run_selftest_v4.py
```

机器摘要：`work/selftest-v4-summary.json`。最终结果 **6/6 通过，0 失败**。输入为本地合成科研内容生成的真实 PDF/PNG/PPTX 文件和真实 LibreOffice 渲染，不是模拟文件，也不是官方固定案例。

| 检查 | 实际结果 |
|---|---|
| 完整四页与 v1 证据同一性 | v1/v4 `evidence_map.pages` 完全相等，`evidence_map.md` 字节相等，仅 tag 从 v1.0.0 升为 v1.3.0；PPTX/PDF/PNG 和动态结果均为 `success` |
| 文多输入 | p1/p2/p4 分别保留 5/6/5 条完整要点，正文实际为 20/19/20 pt；全部页 `text_fit=true`，无文本删改，最终 `success` |
| 图多输入 | 第 2–4 页均插入 manifest 绑定的同一真实 Figure 1（不是声称三张不同论文图），图区均为内容宽度 45%；图像 blob SHA-256 与 manifest 一致，crop=0，无图/文重叠，最终 `success` |
| 局部编辑 | p3 的 title/claim/bullets/notes 更新，结论带同步且对比度正常；证据卡保持，父版保留，编辑版真实渲染并 `success` |
| v1 负面对照 | 移除 EV4 的局部编辑退出 1 且无接受版 PPTX；替换 Figure 1 字节仍报 `SHA-256 mismatch`；25 改为 30 percent 仍报数字不受证据支持 |
| 共享 preflight | 包审计与 6 项 smoke assertions 全部通过 |

## 真实产物与哈希

LibreOffice **26.2.4.2** 实际导出 PDF，PyMuPDF 生成 PNG；PPTX 由 `python-pptx` 重新打开检查页数、备注、图片字节和几何，PNG 由 Pillow 验证。四案均为 **4 页 PPTX + 4 页 PDF + 4 张 1440×810 PNG**，逐页 `text_fit=[true,true,true,true]`。

| 样例与目录 | PPTX bytes / SHA-256 | PDF bytes / SHA-256 | PNG bytes（p1–p4） |
|---|---|---|---|
| 完整：`work/selftest-v4/complete/output` | 63,471 / `ed082b6fd3cb8018e85c4380ea160f52956880c713bb24a268d38f5970c95d6f` | 97,467 / `2e70b58b1856bcb1cc655fc34d9c1c400d655ccc19f11f75d9d7a648323f2c86` | 39,288 / 36,374 / 67,575 / 34,360 |
| 文多：`work/selftest-v4/text-dense/output` | 64,330 / `0ad721815e20689b8514d6f2f39506a5b0257b087574f47666b7d30c14382859` | 111,337 / `e41f3b7c3567ecb72ce1e7f2acb792049fb131ba2de92572b4018e1a9d380945` | 96,541 / 94,033 / 67,575 / 87,266 |
| 图多：`work/selftest-v4/figure-rich/output` | 63,839 / `5ad175d39f588075c95ab688baceb892a4d792cf579beae45593847729e2ac6f` | 96,884 / `c473e33285583f683aa494ccabae9f3531a0e1eb74a2cd9b12483a949abeee40` | 39,288 / 65,488 / 67,575 / 63,805 |
| 局部编辑：`work/selftest-v4/local-edit/edited-output` | 63,518 / `86deceb31ca018b1f259775589e8ea37998fecf8494a0f0c9a0bdec026eb467a` | 98,019 / `82da2ef5bd8d1e48013cb3e2dd259f5fdc999f722a8f8c3610af58119d153f15` | 39,288 / 36,374 / 81,480 / 34,360 |

局部编辑报告：`work/selftest-v4/local-edit/edited-output/edit_report.json`。

- `evidence_preserved=true`，`non_target_unchanged=true`。
- 编辑前非目标页语义 SHA-256：`24cc9897869cd43aa352dc6eb07e029668fac648dd32e6ea32593ee24ef25065`。
- 编辑后非目标页语义 SHA-256：`24cc9897869cd43aa352dc6eb07e029668fac648dd32e6ea32593ee24ef25065`。
- 版本为 v1→v2，目标仅 p3；编辑版 PPTX SHA-256 同上表。

## 逐页看图

最终四案 **16/16 页 PNG 均已实际打开查看**。完整案 p1–p4、文多案 p1–p4、图多案 p1–p4、局部编辑案 p1–p4 均未见明显文字溢出、图/文重叠、图片裁切/拉伸或证据卡大段堆叠。文多页文字完整且在页面内；图多页图表坐标和标签可读。局部编辑 p3 在聚焦看图中发现结论带颜色重置后，仅修复目标页颜色同步并复验；最终 p3 的标题、结论和正文对比度正常，其余非目标页 PNG 哈希与完整案一致。未追加多 Agent 或多轮全量审核。

## Trace 与最终共享 preflight

当前 trace：`work/traces/v4.jsonl`；SHA-256 `372d83ba1062637317a489931a10ce9500f52e12e18914ebb4f3683e13f93357`。

实际命令：

```bash
wsl -d Ubuntu-24.04 -- bash -lc 'playground trace validate --trace "/mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-学术汇报-学术PPT生成与编辑/work/traces/v4.jsonl"'
```

Playground CLI **0.1.61** 返回 `format=jsonl`、`jsonl_events=82`、`usable_events=82`、`valid=true`。另核对角色 user 1 / assistant 47 / tool 34，**82/82 `reused:false`**。机器记录：`work/trace-validate-v4.json`。

最终共享 preflight 实际命令：

```powershell
python outputs/v4/submission/scripts/preflight.py --package outputs/v4/submission --output work/preflight-v4.json --smoke
```

`work/preflight-v4.json`：**passed，0 error，23 个 UTF-8 文本文件，127,967 bytes**；smoke **6/6 true**。无符号链接、缓存、二进制答案层或凭证。`GITHUB_URL.txt` 已更新为 v1.3.0 计划 tag 链接；未 Git、未发布、未验证匿名可访问性。

## 边界

这些结果只证明本地合成输入上的布局、证据保持、局部编辑和真实渲染行为，不代表官方三案、基础 Agent 对照或平台分数。极端长文、复杂中文字体、扫描件/OCR、SmartArt/OLE 和 PowerPoint 原生渲染未在本轮新增认证；布局通过也不等于科学内容审核通过。
