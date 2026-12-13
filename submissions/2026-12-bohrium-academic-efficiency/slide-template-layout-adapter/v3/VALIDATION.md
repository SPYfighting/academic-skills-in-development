# v3 验证记录：学术 PPT 模板与格式适配

日期：2026-12-13。对象：`outputs/v3/submission`；tag `slide-template-layout-adapter-v1.2.0`。v3 从 v1 `outputs/v1/submission`（commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`）完整复制，复制时 18/18 文件 SHA-256 一致。v1 attempt `158524` = **71.6667**，v2 attempt `159332` = **63.3333**；冠军仍为 v1。无官方分项摘要，不推断官方扣分原因。未 Git、未 dry-run、未平台提交。

## 唯一变量与代码边界

仅增加安全文本 placeholder/普通文本框的目标 theme/layout/master 字体家族、字号、实心颜色规范化。段落/run XML 保留粗体、斜体、下划线、删除线、大小写和上标/下标 `baseline`；符号字体、非实心填充、内部/未解析链接及无法确认的文本框继承写入 local exception。文本、数字、图片和备注内容不改变。

代码不变性由 `work/v3-selftest-result.json` 记录：

- `map_deck.py` v1/v3 SHA-256 均为 `f31febe125721ed79967e2674226e224c2815735aa7d1c124538112b6dd1ac53`。
- `render_deck.py` v1/v3 SHA-256 均为 `1dafa916b6778caba412026cbffbce38e22c1f79be28364694193cfe003ad729`。
- `clone_related_shape` AST SHA-256 均为 `b4f84c40eb409f5ae796aa83fc3dfd05869465c5d24350b81805ba67804ad1e5`；`contain` 均为 `cc05e2a61704950967a846c398bdf605422ef0360d046c30651befd02354f0dc`；`picture_aspect_check` 均为 `9151a0c02dac6042296af6baa1122cbfe6e7928feaabd74ced2aeb44826846f5`。

因此布局映射、渲染器、复杂对象复制及原生图片比例函数未沿用 v2 改动。

## 聚焦自验

实际最终命令：`python -B work/run_selftest_v3.py`。机器结果：`work/v3-selftest-result.json`，**6/6 通过，0 失败**，全部为本地合成样例。

1. **目标主题继承 + 6 页内容/渲染**：源稿所有安全文本带直接红色 Arial，与目标 Liberation Sans/目标颜色冲突。保存重开后 13 个安全文本形状全部通过直接格式清除和语义签名检查；真实 layout/master、placeholder idx/type、段落多重集、数字 token、图片 SHA-256、逐页备注均通过。第 2 页粗体/斜体/下划线保留；第 5 页 H2O 下标 `baseline=-25000`、E = mc2 上标 `baseline=30000`、粗体保留；第 6 页普通辅助文本框走 master `otherStyle`。
2. **显式例外**：第 5 页 `Symbol` 符号字体保留并聚合为 `symbol_typeface_preserved`。另一反例删除目标 master `otherStyle` 后，fallback 普通文本框保留源 Arial/红色，记录 `target_text_inheritance_unconfirmed`，内容不变且结果为 `partial`（同时存在 placeholder fallback）。
3. **残留格式反例**：注入一个直接 Arial 后，`theme_normalization_ok=false`、核心状态 `failed`，最终/临时 PPTX 均清理；科学内容检查仍为真。
4. **原生比例反例**：故意增宽 25% 后继续触发 `aspect_ratio_ok=false` 和核心失败，接受态 PPTX 清理。
5. **v1 不变性**：上述两个脚本字节 hash 和三个关键函数 AST hash 全部一致。
6. **共享 smoke**：`preflight.py --package ... --smoke` 通过，包体 18 个 UTF-8 文本文件，无二进制答案层、缓存、符号链接或凭证。

## 真实产物与逐页看图

目录：`work/selftest-v3/theme-positive/output`。

| 产物 | 实际结果 |
|---|---|
| PPTX | 6 页，**51,382 bytes**；SHA-256 `61cc67c9c1aa93d5c509ea2bd32ecf4eaa60ed9cfcc691fd563dcba45a246476` |
| PDF | LibreOffice **26.2.4.2** 实际导出 6 页，**94,217 bytes**；SHA-256 `439fbbcd6732832d58a1e0ef89aef42d7623a6f4528cfbca96518063fba2abcd` |
| PNG | 6 张均 1440×810、nonblank；依次 **31,481 / 48,398 / 54,477 / 47,073 / 60,956 / 51,073 bytes** |
| result | `status=success`；tag `slide-template-layout-adapter-v1.2.0`；6 个 preview；技术成功不表示官方得分或绝对视觉一致性 |

已实际打开并查看 `slide-01.png` 至 `slide-06.png`：封面、长标题、正文、图页、科学格式页和末页均可见；未见越界、遮挡或图片拉伸。第 2 页强调、第 5 页上下标/粗体/符号在渲染中可见；第 6 页辅助文本与页脚分开。源红色已被一致的深色目标样式替代。此处只记录本轮 LibreOffice 图像观察，不推断 PowerPoint 完全相同。

## Trace 与最终包审计

- 当前 trace：`work/traces/v3.jsonl`。
- 实际 CLI：WSL Ubuntu-24.04 中 `playground trace validate --trace /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-学术汇报-学术PPT模板与格式适配/work/traces/v3.jsonl`，CLI **0.1.61**。
- 返回：`jsonl_events=52`、`usable_events=52`、`valid=true`；角色 user 1 / assistant 32 / tool 19，52/52 `reused:false`。记录：`work/trace-validate-v3.json`。
- 最终命令：`python -B outputs/v3/submission/scripts/preflight.py --package outputs/v3/submission --smoke --report work/preflight-v3.json`。
- 最终 `work/preflight-v3.json`：**0 error / 0 warning，18 files，129,016 bytes**。

## 边界

结构检查证明的是直接字体/字号/颜色 XML 清除、真实继承链和局部语义属性保存，不是对任意主题有效字体的完整计算。符号字体、非实心填充、链接和无法确认的继承环境可形成显式例外，因此不声称绝对单一字体/颜色。未运行官方固定三案，未做平台对照，未获得 v3 官方分数；本地合成结果不能证明官方提升。
