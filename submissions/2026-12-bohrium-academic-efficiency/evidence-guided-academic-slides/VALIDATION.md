# v1 实现与定向修复验证记录

日期：2026-12-13（Asia/Shanghai）  
Challenge：`ppt-6ad93034`；ARMI：`ARMI:2611.000074v3`  
Slug / tag：`evidence-guided-academic-slides` / `evidence-guided-academic-slides-v1.0.0`  
范围：本地授权合成论文、模板与局部编辑。未运行官方固定三案或基础 Agent 对照，未执行 Git、dry-run 或平台提交，无平台分数。

## 1. 交付位置、单变量与本轮修复

- 文本包：`outputs/v1/submission/`
- 自检：`work/run_selftest_v1.py`
- 汇总：`work/selftest-v1-summary.json`
- 最终 trace：`work/traces/v1.jsonl`
- CLI 校验：`work/trace-validate-v1.json`
- 共享 preflight：`work/preflight-v1.json`

首版唯一实验变量仍是 **v0 来源/原文定位 → v1 页级证据卡及数字/单位、图号、因果范围硬校验**。本轮没有引入模板重构、图表重绘、页序搜索或另一题的母版适配变量；修复仅强化同一证据绑定及既有交付门：

1. `contract.py` 保留列表/字段映射形式的原始 `output_contract`，新增递归 JSON Schema `properties`/`required` 遍历。`build_result.py` 对嵌套必填缺失保留 `null` 和限制，核心有效时只能 `partial`，不能 `success`；完整真实产物探针覆盖 `partial → success → failed`。
2. `discover_case.py` 在 manifest 阶段写出 `figure_manifest.json`，并在 `evidence_index.json.figure_assets` 记录 `figure_id`、输入相对路径、实际素材字节 SHA-256 和来源。`deck_plan.py` 现在强制读取真正的同名 sibling manifest，要求其与 `evidence_index.figure_assets` 的 `figure_id/path/sha256` 投影逐项完全一致，并对 manifest 中每个实际图片重新计算 SHA-256；随后才允许一个 `figure_path` 使用恰好一个来源绑定。换路径、换图片字节、单独篡改 evidence index hash、单独篡改真正 manifest 的 path/hash 均拒绝，失败构建不会复制不一致 manifest。该机制证明来源字节绑定，**不声称通用视觉语义识别**。
3. `edit_deck.py` 先保存 `presentation.candidate.tmp.pptx`，重开后通过证据与非目标页语义对象检查才原子提升为 `presentation.pptx`。失败清理编辑输出目录中的最终/候选 PPTX，但不删除父版本；陈旧接受版也会被清除。

## 2. 最终全量自测

实际命令：

```powershell
python -B work/run_selftest_v1.py
```

最终 `work/selftest-v1-summary.json`：

```json
{"success":true,"synthetic":true,"official_score":false,"test_count":18,"passed":18,"failed":0,"failures":[]}
```

环境：Windows x64，Python 3.9.13；`python-pptx`、`pdfplumber`、PyMuPDF、Pillow、Matplotlib 可用。真实渲染器为 **LibreOffice 26.2.4.2 0229ac93fcf0d7cbc6376066c6f35021cef002dc**。

| # | 测试 | 最终观察 |
|---:|---|---|
| 1 | 正向端到端与 v0/v1 合法页一致性 | 4 页 PPTX/PDF/PNG、4 页备注、双 manifest 与实际图片 hash 一致，动态 `success` |
| 2 | 错原文引句 | v0/v1 均拒绝 |
| 3 | 99 percent 替换原文 25 percent | v0 放行；v1 报 `numbers not supported` |
| 4 | Figure 2 替换 Figure 1 | v0 放行；v1 报本页证据不支持 |
| 5 | 因果扩大 | v0 放行；v1 报 `causal claim not supported` |
| 6 | 缺图路径 | 拒绝且不生成替代图/PPTX |
| 7 | 不相关图片路径、替换绑定图片字节、单独篡改 evidence index hash | 三个独立子案分别报路径绑定错误或 `SHA-256 mismatch`；原负例保留且名实一致 |
| 8 | 只改真正 `figure_manifest.json` 的 path/hash | 两个独立子案均报双 manifest 不一致；构建返回 1，无 PPTX，且不复制不一致 manifest |
| 9 | p3 局部编辑 | 候选提升成功；EV3/EV4 保持，非目标页哈希不变，v1→v2，真实渲染后 `success` |
| 10 | 局部编辑移除证据 + 预置陈旧最终/候选文件 | 返回失败；两个接受版路径均不存在 |
| 11 | 候选保存后的非目标页变化 | 模拟重开检查发现变化，候选不提升，父 PPTX 保留 |
| 12 | 无 title/body/picture 占位符 | 可编辑降级稿真实渲染，限制明确，结果 `partial` |
| 13 | 渲染器不可用 | 保留核心、删除陈旧 PDF/PNG，结果 `partial` |
| 14 | 三类核心文件分别缺失 | 缺 PPTX、证据映射或版本均为 `failed` |
| 15 | 原动态字段与嵌套 override | 原契约形式仍支持；缺失 `partial`，真实填值后 `success` |
| 16 | JSON Schema 嵌套必填 + 完整 build_result 探针 | 真实 4 页渲染产物上依次验证 `partial`、`success`、核心证据缺失 `failed`；输入契约不变 |
| 17 | 双安装路径与无关 cwd | 两个等价安装目录 smoke 均 0 error |
| 18 | 共享 preflight/包审计与二进制拒收 | 正式包 0 error；伪 PPTX 副本被拒绝 |

本地 v0 是自检内实现的最小“证据 ID + PDF 页/引文”对照，不是平台基础 Agent。上述结果只适用于合成错误集。

## 3. 最终真实 PPTX/PDF/PNG 与看图

自检内部对正向、局部编辑、无占位符和动态契约样例调用 `render_deck.py`。LibreOffice 实际导出 PDF，PyMuPDF 从该 PDF 生成 1440×810 PNG；不是空白占位或伪渲染。

### 正向

目录：`work/selftest-v1/positive/output/`

| 产物 | 最终实测 |
|---|---|
| `presentation.pptx` | 4 页可编辑 Open XML，4/4 备注，**62,034 bytes**；SHA-256 `823cc7c8d0f859c5922a12f0de5f02d41700f09664de667b422bd2352854c4a9` |
| `presentation.pdf` | 4 页，**86,946 bytes**；SHA-256 `f711f8a408e0376ad06fcd1d9d97ceb61c1f80ba0ddb17c5d8972c973466f6f6` |
| `slide-01.png`…`slide-04.png` | **33,938 / 27,293 / 50,124 / 27,230 bytes**；均 1440×810、非空 |
| `figure_manifest.json` / `evidence_map.json` | Figure 1 的 manifest path、预期/实际 SHA-256 一致；`visual_semantic_recognition=false` |
| `result.json` | 原动态契约完整，`status=success`，`limitations=[]` |

实际打开本轮正向第 1–4 页和局部编辑后第 3 页（5/5）。未见图/文重叠、图片拉伸/裁切、明显文字溢出或缺字。上述文件大小/hash 均按本轮最终产物重新计算；该观察不证明 PowerPoint 原生渲染或任意复杂模板无差异。

### 局部编辑与降级

- 编辑版 PPTX：**62,041 bytes**；SHA-256 `03e779c6c7081db9016c435c05e66291749c8706df603931e1b0edd2000f11c8`。
- 编辑版 PDF：**86,943 bytes**；SHA-256 `c2fcba7d8cd6fb0ae7dce14af4fb0b3daa777784247ed3757ee42676c106412a`。
- 非目标页语义对象前后 SHA-256 均为 `7e7efd076418f99ebb1bba2a12cc307b2b6079d470b6159e5d3262c6235c933e`；`versions.json` 当前 v2、父版本 v1。
- 无占位符降级 PPTX/PDF：**55,547 / 60,541 bytes**；结果 `partial`，核心可编辑件保留。

## 4. 最终共享 preflight、包体与 trace

实际入口：

```powershell
python -B outputs/v1/submission/scripts/preflight.py --package outputs/v1/submission --output work/preflight-v1.json --smoke
```

最终观察：`status=passed`、`error_count=0`、smoke 6/6 断言为 true。smoke 仅检查空输出目录的诚实 `failed` 结果组装；完整成功/部分/失败探针由第 16 项真实产物测试承担。

- 包体：**23 个 UTF-8 文本文件，117,983 bytes**。
- 无二进制 PPT/PDF/PNG、无符号链接、无 `__pycache__`、无凭证；必需文档和示例齐全。

实际 CLI：

```powershell
wsl -d Ubuntu-24.04 -- bash -lc 'playground trace validate --trace "/mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-学术汇报-学术PPT生成与编辑/work/traces/v1.jsonl"'
```

最终观察：`format=jsonl`、`jsonl_events=260`、`usable_events=260`、`valid=true`，CLI 0.1.61。角色为 **user 1 / assistant 148 / tool 111**；脚本另逐行确认 **260/260 `reused:false`**。未执行 `playground submit` 或 dry-run。

## 5. 风险与停止边界

1. 正式 Wenyon 案例因无 Vouch session 未获取；实际正式契约、模板和起始稿不可见。本地测试不能替代官方三案三重复。
2. hash 绑定不识别图片语义，也不能防止同时替换素材及两份 manifest 记录的协同伪造；正式来源仍需审阅。
3. 数字/单位和因果检查是保守词面门，不是通用科学蕴含或因果推断；扫描/OCR、复杂单位与跨页表格未系统验证。
4. 非目标比较覆盖形状身份、类型、文本、几何、图片 hash 和备注，不完整证明 SmartArt、OLE、动画和嵌入字体等全部 Open XML 状态不变。
5. 真实渲染仅验证 LibreOffice；PowerPoint 原生渲染、复杂字体替换、多语言排版和大型模板未验证。
6. 未 Git、未推送、未匿名核验计划 GitHub 链接、未提交；无官方效果或分数声称。

最终状态：**18/18 通过，真实渲染与 5/5 看图完成，trace 260/260 有效，preflight/包审计 0 error，包体 117,983 bytes**。
