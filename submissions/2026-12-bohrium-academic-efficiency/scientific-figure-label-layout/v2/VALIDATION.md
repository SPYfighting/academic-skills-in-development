# G04 v2 实现与聚焦验证记录

日期：2026-12-13（Asia/Shanghai）。范围：从 v1 包复制实现 v2、聚焦合成自验、共享 preflight smoke、CLI trace validate。**未执行 Git、平台提交、dry-run 或独立多轮审核；没有 v2 官方成绩，也不声称官方隐藏案例效果。**

## 1. 基线、包与唯一变量

- v1：attempt `158510`，最终 **96/100**，`scoreIsFinal=true`，无分项摘要；commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`；原包 `outputs/v1/submission` 保留不覆盖。
- v2：`outputs/v2/submission`；tag 链接已更新为 `scientific-figure-label-layout-v1.1.0`。
- 唯一变量：精确文字修改由“允许生成式整图编辑”改为“原图像素/矢量对象保留的画布锁定局部文字渲染”。
- v1 逐标签 ID／精确目标／语言绑定／限定语／显式换行／渲染后逐字门禁不变，不自行翻译或删限定。
- v1 真实 `generate_image` 自制样例的画布尺寸变化、曲线/标记漂移和重复水印仅是既有实际观察，**不是官方 96 分的已知扣分原因**。

假设与回滚详见 `work/v2-假设卡.md`；失败可回到完整 v1 包及上述 commit/96 分基线。

## 2. 实现改动

1. 新增 `scripts/canvas_lock.py`：
   - SVG→SVG 确定性局部文字对象替换：目标通过 `data-label-id` 或唯一精确 `source_text` 定位，在原父节点位置插入新目标文字，不生成新画布。
   - 独立 SVG 审计：读取实际源/最终文件，比较 `width`、`height`、`viewBox`，排除目标文字后递归比较完整 DOM；除不渲染的 `data-non-target-id` 审计绑定外，对象、属性、路径、颜色、transform 和字符均参与比较。
   - PNG→PNG 独立审计：标准库解码非隔行 8-bit color type 0/2/3/4/6，检查尺寸并逐像素要求目标区域外零变化；不依赖人工布尔 sidecar。
   - 生成式辅助仅允许目标区域内局部背景修复，最终必须确定性装配；最终哈希若来自 `harness-image` 整图结果则失败。
2. 更新 `scripts/label_layout.py`：新增 `local-render`，兼容 `mock-render` 也转到同一局部渲染器；正式来源只接受绑定源/最终哈希且 `whole_image_replacement=false` 的 `deterministic-vector` / `deterministic-raster`；新增 `canvas_audit.json`、QA 画布/非目标检查和 `result.canvas_locked`。
3. SVG 内置渲染默认 synthetic/partial；`--execution-mode official` 初始视觉状态为 `unreviewed`，必须打开实际最终图并记录 agent 复核后才可能成功。
4. PNG 提供真实解码像素门禁，但**未宣称内置 PNG 文字绘制**；实际绘制需运行环境确定性编辑器。JPEG/WebP 和不支持的 PNG 编码 fail closed，不能用整图生成绕过。
5. 更新 `SKILL.md`、`README.md`、`CHANGELOG.md`、`SUBMISSION.md`、两份 references 和 `GITHUB_URL.txt`。提交包仍只含文本资源，不含测试图片。

## 3. 最终聚焦自验

实际执行：

```text
python work/run_selftest_v2.py
```

最终 `work/selftest-v2-summary.json`：

```json
{"success": true, "synthetic": true, "official_score": false, "test_count": 15, "passed": 15, "failed": 0, "failures": []}
```

15 项测试（一项可含多个同类变体）：

1. **v1/v2 契约不变**：英文、双语、科学符号三个相同输入分别用 v1/v2 prepare，`label_manifest.json` 与 `layout_plan.json` 完全相等，`contract_version=label-contract-v1`。
2. **真实源 SVG 正例**：英文结果 1000×600 与源相同；源/最终非目标对象 SHA-256 均为 `6b97b829c3904614b7361f4ba4eb3a7e5756273d117464d94675edc730cb29e5`，三个保护对象通过；`Dose–response (p < 0.05)` 与 `Concentration (µM)` 精确。
3. **双语正例**：输入给定中英标题、限定语与 `浓度（µM）` 逐字通过，画布 1200×700 不变。
4. **科学符号正例**：`α`、`β`、`µg·m⁻²·s⁻¹`、`°C`、`H₂O`、`10⁻⁶` 精确且画布审计通过。
5. **显式/软换行**：目标中的显式 `\n` 保留，自动软换行不增字符；同输入错字被门禁拒绝，画布审计仍通过。
6. **逐标签负例**：删限定、额外语言、漏标签均生成 failed 结果。
7. **非目标文字负例**：漏字、改字、缺节点、额外文字均被拒绝。
8. **整图重绘/包装负例**：`whole-canvas image replacement/wrapper is forbidden`，`canvas_locked=false`。
9. **尺寸变化负例**：实际 SVG 宽度变化触发尺寸与画布属性错误。
10. **非目标矢量漂移负例**：保护路径 `N_BLUE_CURVE` 改变后，完整 DOM 与保护对象检查均失败。
11. **最终生成式来源负例**：故意构造的 `harness-image` 最终哈希来源被拒绝，同时要求确定性 final run；这是负例 fixture，不是真实模型调用或官方证据。
12. **实际 PNG 像素审计**：40×30 RGBA 源图仅改目标内一个像素时通过且目标外变化数为 0；改目标外一个像素时报 `1` 个变化；41×30 输出报尺寸变化。
13. **缺图异常**：仍完整生成 failed `result.json` / `qa.json` / `label_audit.json` / `canvas_audit.json`，无 `UnboundLocalError`。
14. **外部图片异常**：外部 `--image` 完整失败落盘，不进入 `outputs`，无 `relative_to ValueError`。
15. **包审计**：23 个文本文件、大小与单文件限制均通过，无凭证/本地个人路径等错误。

代表性机器证据：

- `work/selftest-v2/english-positive/output/canvas_audit.json`：`pass=true`、尺寸相同、非目标对象哈希相同。
- `work/selftest-v2/vector-drift/output/canvas_audit.json`：`N_BLUE_CURVE pass=false`。
- `work/selftest-v2/whole-redraw/output/result.json`：failed。
- `work/selftest-v2/missing-image/output/result.json`：failed，包含 `canvas_audit.json`。

所有正例 synthetic/partial；测试只证明实现行为，不是官方效果。

## 4. 共享 preflight 与最终包体

实际执行（WSL）：

```text
python3 bohrium/helpers/preflight_pkg.py outputs/v2/submission --smoke --json work/preflight-v2.json
```

最终 `work/preflight-v2.json`：

- `ok=true`，`errors=[]`，`warnings=[]`；
- **23 个文件，120,685 bytes，最大单文件 48,608 bytes**；
- `work_initially_empty=true`，smoke `exit_code=0`；
- `local-render` 输出 `canvas_locked=true`、`non_target_preserved=true`；
- `result.json` 核心 `outputs` 有效，状态 synthetic/partial。

包路径：`outputs/v2/submission`。`GITHUB_URL.txt` 第一行为：

```text
https://github.com/SPYfighting/academic-skills-in-development/tree/scientific-figure-label-layout-v1.1.0/skills/scientific-figure-label-layout
```

按任务边界未执行 Git，故这里是计划 tag 链接更新，未声称本轮已发布或验证匿名 HTTP 可访问。

## 5. Trace 与 CLI validate

最终 trace：`work/traces/v2.jsonl`。由本次 15 项测试的命令/输出及当前任务、实现说明组成；角色计数 user 1、assistant 94、tool 62，共 **157** 条，**157/157 `reused:false`**。

Windows PATH 中无 `playground` 命令；使用既有 WSL CLI `/home/dev/.local/bin/playground` 实际执行：

```text
playground trace validate --trace work/traces/v2.jsonl
```

结果保存为 `work/trace-v2-validation.json`：`jsonl_events=157`、`usable_events=157`、`valid=true`。

最终 trace **116,361 bytes**，SHA-256：

`034ecec65d7b15799b953c74be454fe1aeb089f03a9369d102cb4f0a77fff543`

汇总机器证据另见 `work/v2-artifact-summary.json`。

## 6. 边界与未完成事项

- 未执行平台提交或 dry-run，因此没有 v2 attempt、bundle、官方分数或提升结论；v1 96 仍是最佳官方基线。
- 内置 PNG 功能仅为画布/像素审计，PNG 文字绘制需要运行时确定性编辑器；复杂字体、glyph、富文本基线和最终小字视觉读取仍需复核。
- SVG DOM 审计保留非目标对象，但不替代文字外观/排版视觉复核；PNG 目标区域内允许变化，跨区域保护仍依赖布局与视觉检查。
- 本轮没有调用图像生成模型，没有将合成 SVG/PNG 结果描述为官方案例效果；没有新增独立多轮审核。
