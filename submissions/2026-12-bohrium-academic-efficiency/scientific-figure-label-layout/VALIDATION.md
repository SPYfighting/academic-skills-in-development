# G04 v1 实现与验证记录

日期：2026-12-13（Asia/Shanghai）。范围：G04 首轮审核问题修复、本地合法合成输入回归、既有真实 Harness 图像工具失败证据的重新验收。**本轮未执行 Git、平台提交或 dry-run；没有官方隐藏案例成绩或官方分数。**

## 1. 交付物与唯一变量

- 提交目录：`outputs/v1/submission`。
- slug：`scientific-figure-label-layout`；计划 tag：`scientific-figure-label-layout-v1.0.0`。
- 入口：`SKILL.md`，含有效 `name` / `description` frontmatter，且只有一个以 `# preflight-smoke` 开始的 bash/sh 块。
- 完整文件：`SUBMISSION.md`、`README.md`、`CHANGELOG.md`、`LICENSE`、`NOTICE.md`、`GITHUB_URL.txt`、三个脚本、两份规则参考、一个 schema、英文/双语/科学符号合成输入示例。
- 唯一实验变量：v1 启用逐标签 ID／输入给定目标文字／语言绑定与渲染后核对；v0 对照仅关闭该目标标签门禁。布局、图像、文字测量、非目标核对、视觉复核和动态结果流程不变。
- 不自行翻译、不删限定语、不增加未要求语言；中文操作提示不改变英文输出绑定。
- 真实 `generate_image` 图片与失败记录继续只放在 `work/real-v1`，提交包仍为 22 个文本文件，不含真实/合成结果 PNG 或失败证据副本。

## 2. 首轮审核问题修复

### 2.1 图片异常仍完整落盘

`scripts/label_layout.py` 的 `validate` 在检查图片前初始化 `svg_records=None`，因此缺图分支不再触发 `UnboundLocalError`。实际图片路径只有在位于输出目录内时才调用 `relative_to`；外部 `--image` 以实际绝对路径写入 `image_file`，但不列入提交 `outputs`，并明确报错。缺图时不再信任陈旧 sidecar，目标标签按缺失审核。

两条回归均返回预期的非零验证状态，但没有异常丢弃结果：

- `work/selftest-v1/missing-image-result/output/`：`result.json`、`qa.json`、`label_audit.json` 完整，`status=failed`、`qa.ok=false`，错误含 `modified image is missing or empty`。
- `work/selftest-v1/external-image-result/output/`：同样完整落盘并失败，错误含 `modified image must be inside output directory`；外部图片路径不进入 `outputs`。

### 2.2 显式换行与自动软换行

- `_wrap_segments` 返回精确文字切片及 `none` / `explicit` / `soft` 断行类型，重建结果必须逐字等于目标文字。
- mock 的 `<tspan>` 写入 `data-break-before`；`extract_svg_labels` 只把 `explicit` 还原为 `\n`，软换行连接时不添加换行。
- `work/selftest-v1/explicit-newline/output/rendered_labels.json` 的 `L_TITLE` 保留目标中的 `\n(p < 0.05)`；同一布局同时含 2 个软换行和 1 个显式换行，正例通过。
- `explicit-newline-typo` 使用同一输入，仅注入首字符错误；显式换行仍在，验证以 `character mismatch` 失败。

### 2.3 非目标 SVG 文本逐字核对

- mock 从实际源 SVG 复制非目标 `<text>` 节点并绑定 `data-non-target-id`，不是仅根据布尔值或 ID 宣称保留。
- 验证器重新读取最终 SVG，按 `non_target_text` 的 ID 和完整字符串逐字比较；检查缺失节点、漏字、改字、重复/未知 ID 以及所有未分类额外 `<text>`。
- 已有 `data-label-id` + `data-language` 的目标标签节点只进入目标审核，不会被报作 unexpected 非目标文字。
- `label_audit.json.non_target_text` 保存实际/期望文本、额外节点和错误；`qa.json.checks.non_target_text` 独立反映该门禁。
- 正例 `non-target-exact-positive` 的 3 个非目标文本全部精确通过，2 个目标标签也全部通过且 `unexpected_records=[]`。
- 反例分别验证：`N_X` 漏掉末尾字符、`N_X` 首字符替换、整个 `N_X` 节点缺失、额外 `INJECTED-EXTRA-NON-TARGET`，均失败并生成完整 QA/result。

## 3. 其他实现行为

1. `prepare`：解析精确标签契约，检查必需目标文字/语言、重复 ID、限定语、源图和安全输出路径；以标准库 Unicode 宽度估计换行、字号、溢出、标签重叠、保护区域重叠和画布边界。
2. 真实工具请求：生成包含源图哈希、精确标签和输出语言的请求；正式运行要求实际 Harness image run 绑定源图和最终图哈希。
3. `mock-render`：仅用于合成 SVG 实现测试，始终 synthetic/partial，不能冒充真实工具。
4. `validate`：比较预期/实际标签键集与逐字符文本，检测字符差异、限定语遗漏、额外语言和漏标签；另检查实际 SVG 非目标文字、非目标视觉复核、图像哈希绑定、真实工具来源、动态必填字段和产物。
5. `result.json`：动态读取 `output_contract`；未知字段为 null/partial 或接受真实 `--field`，禁止覆盖 `case_id`、`status`、`outputs` 等权威字段。

## 4. 合成自测（最终运行）

执行：

```text
wsl.exe bash -lc 'export PYTHONDONTWRITEBYTECODE=1; python3 "/mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研绘图-文字修正与中英双语排版/work/run_selftest_v1.py"'
```

最终观察（`work/selftest-v1-summary.json`）：

```json
{"success": true, "synthetic": true, "official_score": false, "test_count": 22, "passed": 22, "failed": 0, "failures": []}
```

22 项覆盖：

1. 精确英文正例：中文说明仍只输出英文，en dash、`(p < 0.05)` 和 `µ` 完整。
2. 双语正例：两个标签各两个语言绑定，限定语完整，无额外语言。
3. 科学符号：`α`、`β`、`µg·m⁻²·s⁻¹`、`°C`、`H₂O`、`10⁻⁶` 精确一致。
4. 显式换行正例、自动软换行不增加字符，以及同输入错字反例。
5. 单变量 v0/v1：同一字符错误 SVG 的 SHA-256 不变；v0 未拦截目标错字，v1 报 `character mismatch`。
6. 限定语删除被定位到标签。
7. 未要求语言记录被拒绝。
8. 漏渲染标签被拒绝。
9. 缺图仍生成完整 failed result/QA/audit，无 `UnboundLocalError`。
10. 输出目录外 `--image` 仍生成完整 failed result/QA/audit，无 `relative_to ValueError`。
11. 非目标实际 SVG 文本正例，目标标签不误报 unexpected。
12. 非目标漏字及缺失节点被拒绝。
13. 非目标改字被拒绝。
14. 非目标额外 SVG 文本被拒绝，目标标签自身仍通过。
15. 非目标视觉保护失败及保护 ID 不匹配被拒绝。
16. 渲染前文字溢出和标签重叠被拒绝。
17. 动态点路径字段、未知字段 partial、真实覆盖值和权威字段防篡改。
18. `/skills/weekly-skill` 与 `/app/submission` 两种安装路径均完成全流程；每个 shell 都初始化 `SKILL_DIR`。
19. 重复标签 ID、缺失源图等异常清晰失败。
20. 图像哈希绑定及 sidecar 与实际 SVG 文本不一致的篡改检测。
21. 正式包审计通过。
22. 二进制 PNG 被包审计拒绝。

所有 mock 正例结果均为 `partial`，负例如实失败；没有把 mock 记为真实模型成功。

## 5. 真实 Harness 图像工具失败证据与复验

既有实际调用 `functions.generate_image`（2026-12-12）：

1. 从自制提示生成英文合成源图 `work/real-v1/input/source.png`（1448×1148）。
2. 以该图为 reference 实际编辑两个目标标签，返回 `work/real-v1/output/corrected.png`（1408×1181）。
3. 另做一次水印修复备选，但未选作最终证据。
4. 使用 `read_image` 打开源图与选定编辑图，逐标签视觉转写并比较。

本修复轮没有再次调用图像模型；重新执行 `work/finalize_real_v1.py`，保留上述实际工具/视觉观察并用当前代码重新 prepare 和 validate。证据：

- `work/real-v1/output/generation_runs.json`：真实 Harness run，源图和最终图哈希链通过；未编造模型或 request ID。
- `work/real-v1/output/rendered_labels.json`：最终图哈希绑定、`agent-visual-transcription`。
- `work/real-v1/output/label_audit.json`：目标标签 `pass=true`；`L_TITLE` 实际文本精确为 `Dose–response (p < 0.05)`，`L_Y` 为 `Concentration (µM)`。
- `work/real-v1/output/qa.json`：目标标签契约和真实工具来源检查通过，视觉复核检查失败。
- `work/real-v1/output/result.json`：`status=failed`、`synthetic=false`、`gate_enabled=true`。
- `work/real-v1-summary.json`：最终图片 SHA-256 为 `0d006997bfd7a7be3ede5247f2060586bc5b6c40bde8fbefb366ef9a0dc9bbd5`。

**失败原因（既有实际视觉观察，原样保留）**：画布尺寸改变；部分曲线/标记位置相对源图变化；工具新增重复水印带。真实样例因此没有被写成成功，体现了“标签正确不能替代非目标保护”。材料仍是自制合成案例，不是官方测试。

## 6. 共享 preflight 与包审计

执行共享 helper：

```text
python3 bohrium/helpers/preflight_pkg.py outputs/v1/submission --smoke --json work/preflight-v1.json
```

最终在 WSL 绝对路径执行，观察 `work/preflight-v1.json`：

- `ok=true`，`errors=[]`，`warnings=[]`；
- 22 个文件，总计 **89,033 bytes**，最大单文件 **46,107 bytes**；
- `work_initially_empty=true`，smoke `exit_code=0`；
- 实际产生 `output/result.json`，核心字段 `outputs` 有效，状态为 synthetic/partial。

独立包审计 `work/package-v1-audit.json` 同样为 `ok=true`、22 个文件、89,033 bytes、最大单文件 46,107 bytes、0 错误、0 警告。

## 7. Trace

最终文件：`work/traces/v1.jsonl`。它由当前 22 项 selftest 命令/输出与既有真实 Harness 调用、视觉复核和当前真实 validate 复验记录组成；本轮先清空再生成，未复用旧 trace 事件。

执行：

```text
playground trace validate --trace work/traces/v1.jsonl
```

观察（`work/trace-v1-validation.json`）：`jsonl_events=199`、`usable_events=199`、`valid=true`。另行结构化检查：user 2、assistant 122、tool 75；199/199 均 `reused:false`。trace 文件为 129,868 bytes，SHA-256：

`2b29ffcd905e81affb1edd12ddc0fc66892bea3b77cf1000a707a4fdb8a364f2`

## 8. 风险与未完成事项

- 真实生成式编辑已出现非目标漂移；当前真实样例失败，不代表 Skill 已在官方案例成功。
- raster 渲染后文本核对是 agent 视觉转写，不是独立 OCR；视觉记录必须与最终图哈希绑定，复杂小字仍有误读风险。
- SVG 非目标文字已按最终 DOM 逐字核对，但图形、颜色、曲线和位置关系仍需视觉复核，DOM 文本正确不代表像素完全保留。
- 文字测量是标准库估计，不能证明具体字体 glyph 覆盖、富文本基线或所有科学排版正确；视觉复核仍必需。
- Wenyon 官方案例、真实 `output_contract`、字体和 `environment/resources.yaml` 未获取；动态契约只由合成变体验证。
- `GITHUB_URL.txt` 使用计划 tag；按本任务边界未执行 Git，故公开链接/5 分材料未验证，不能声称已发布。
- 未执行 dry-run、平台提交或官方评分；`SUBMISSION.md` 的 22 项、22 文件、199 trace 和真实 failed 状态与上述最终证据一致。
