# G04 v3 实现与聚焦验证记录

日期：2026-12-13（Asia/Shanghai）。范围：从 v2 冠军包复制实现 v3、真实栅格合成样例、共享 preflight smoke、当前 trace 的 CLI validate。**未执行 Git、平台提交、dry-run 或独立多轮审核；没有 v3 官方成绩。**

## 1. 基线、包与唯一变量

- v2 attempt `159322` 最终 **97/100**，`scoreIsFinal=true`，为当前冠军；v1 attempt `158510` 为 96/100；配额 2/5。无分项摘要，不归因官方分差。
- v3 从 `outputs/v2/submission` 复制到 `outputs/v3/submission`，`GITHUB_URL.txt` 更新为计划 tag `scientific-figure-label-layout-v1.2.0`；未发布该 tag。
- 唯一变量：为 RGB/RGBA PNG 增加显式目标框内的本地字体确定性文字绘制。v1 逐标签契约和 v2 SVG 路径不变；禁止真实生图模型整图替换。
- JPEG 无已验证的无损局部重编码链，因此绘制与审计都明确拒绝，绝不写 `pass=true` 或像素锁通过。

## 2. 实现改动

1. `scripts/canvas_lock.py`：
   - SVG 原函数和对象替换逻辑保持；PNG 分发到新增 `_render_png_local`。
   - Pillow 解码后仅允许 RGB/RGBA；检查源哈希、解码尺寸、显式本地字体路径和字体 SHA-256。
   - 读取 SFNT/TTC 的 Unicode cmap（format 0/4/6/12），目标码点缺 glyph 时明确失败；再用 Pillow `textbbox` 检查实际 glyph 边界。
   - 旧目标背景只在用户矩形内清理。每个语言在透明 tile 中绘制，再通过 tile alpha 贴回，抗锯齿不能越出目标框。
   - 保留源 RGB/RGBA 模式和尺寸；保存后由独立标准库解码器重新读取源/最终文件，逐点比较目标框外所有像素，并比较 PNG IHDR 色彩类型。
   - JPEG 返回 `jpeg-lossy-reencoding-refused`，`pass=false`、`canvas_locked=false`。非零旋转、其他格式/模式 fail closed。
2. `scripts/label_layout.py`：仅增加可选 `font.path`/`font.sha256` 规范化、PNG 命令来源的 synthetic 验证及 official 视觉转录门禁；未提供字体路径时，三个旧 SVG manifest/layout 与 v2 完全相等。
3. `rendered_labels.json.method=deterministic-raster-command` 只表示执行命令绑定，不是 OCR/视觉证据；只有 synthetic fixture 可用。official 必须改为实际观察后的 `agent-visual-transcription`，未复核结果保持 failed。
4. 新增 `requirements-raster.txt` 固定 `Pillow==9.2.0`；SVG 和 PNG 像素审计仍只用标准库。字体不分发、不下载。
5. 更新 `SKILL.md`、`README.md`、`CHANGELOG.md`、`SUBMISSION.md`、references、schema、NOTICE 和 GitHub tag 链接。提交包不含图片。

## 3. 环境与可复现依赖

实际 Windows 测试环境：

- Python **3.9.13**；Pillow **9.2.0**（导入实测）。
- `C:\Windows\Fonts\NotoSansSC-VF.ttf`，SHA-256 `763146584cf0710223441356b4395e279021b0806c196614377a7a0174ae074a`。
- `C:\Windows\Fonts\seguisym.ttf`，SHA-256 `a4a35dcc62cd30e1a6c97b695ecef83e59d2b149e3af834f6a49f11851d56b37`。
- 共享 smoke 和 CLI trace validate 在既有 WSL 环境执行；CLI 为 `/home/dev/.local/bin/playground`。

这些是本机事实，不是官方 Harness 资源保证。运行环境缺 Pillow 或这些字体时须安装固定依赖并提供允许使用的本地字体，或保持失败/partial；不得伪造成功。

## 4. 最终聚焦自验

实际执行：

```text
python work/run_selftest_v3.py
```

最终 `work/selftest-v3-summary.json`：

```json
{"success": true, "synthetic": true, "official_score": false, "test_count": 13, "passed": 13, "failed": 0, "failures": []}
```

13 项测试（一项可含多个变体）：

1. **SVG 路径/契约 parity**：英文、双语、符号三个案例的 v2/v3 manifest/layout 完全相等；英文 SVG 最终字节完全一致，v3 canvas audit 通过。
2. **真实 RGB PNG 正例**：800×450；`Dose–response (p < 0.05)` 与 `α β µg·m⁻²·s⁻¹ H₂O 10⁻⁶ at 25 °C` 逐字匹配，RGB 模式不变，结果 synthetic/partial。
3. **真实 RGBA PNG 双语正例**：800×480；输入给定英文/中文标题和 `Concentration (µM)`／`浓度（µM）` 四组绑定逐字匹配，RGBA 不变。
4. **重复执行确定性**：相同 manifest/layout 分别渲染，完整 PNG 字节相同；SHA-256 均为 `cc6edcdd1d9f3d1c754afb4122185396d914219b4f7f26db0b7fccd575633e9f`。
5. **目标外单像素负例**：在 `(799,449)` 改一个像素，审计和独立逐点循环都报告目标外变化 **1**，`pass=false`。
6. **目标框越界负例**：800 宽源图的标签右边界超出画布，prepare 返回 `label outside source canvas`。
7. **色彩模式负例**：RGBA 输出转 RGB 后，返回 `PNG color mode changed: RGBA -> RGB`，`color_mode_preserved=false`、`canvas_locked=false`。
8. **JPEG 策略负例**：local-render exit 1、不生成 `corrected.jpg`；即使直接审计源 JPEG 自身，也返回 `pass=false`，不声称像素锁。
9. **字体路径/文件负例**：缺 `font.path` 在 render 失败，不存在字体在 prepare 失败，均无伪造结果图。
10. **Pillow 不可用负例**：子进程仅阻断 `PIL` 导入，local-render exit 1，明确 `Pillow is unavailable`，不生成 `corrected.png`。
11. **缺科学 glyph 负例**：Noto Sans SC 对符号串缺 `U+2076`、`U+207B`、`U+2082`，绘制前明确拒绝；正例 Segoe UI Symbol cmap 覆盖完整。
12. **official 未复核负例**：虽然像素/模式审计通过，但未视觉转录的 official 结果仍 failed，错误含 `visual review did not pass` 和 `official raster labels require agent-visual-transcription`。
13. **包审计**：24 个文本文件，大小/类型/frontmatter/GitHub 不可变链接规则均通过。

### 非目标逐点数字

两条独立路径均执行：提交脚本的标准库 PNG 解码审计，以及测试脚本用 Pillow 解码为 RGBA 后对全画布逐坐标 `getpixel` 比较；色彩模式另由 IHDR 检查。

| 用例 | 画布 | 模式 | 目标外比较像素 | 目标外变化 | 结果 |
|---|---|---|---:|---:|---|
| RGB 英文/符号正例 | 800×450 = 360,000 | RGB→RGB | **263,800** | **0** | canvas audit pass；synthetic/partial |
| RGBA 中英双语正例 | 800×480 = 384,000 | RGBA→RGBA | **199,000** | **0** | canvas audit pass；synthetic/partial |
| 目标外单像素负例 | 800×450 | RGB→RGB | **263,800** | **1** | failed，坐标 `(799,449)` |

机器证据：`work/v3-raster-evidence.json`、`work/selftest-v3/*/output/canvas_audit.json`。

### 实际视觉打开检查

通过图像读取工具实际打开：

- `work/selftest-v3/rgb-positive/output/corrected.png`
- `work/selftest-v3/rgba-positive/output/corrected.png`

最终图未见方框、裁切、重叠或目标外曲线/标记/非目标文字变化。初版 Noto 符号正例曾实际观察到方框，因此没有作为成功交付；随后加入 cmap 检查、改用覆盖完整的 Segoe UI Symbol 并重跑。最终观察仅针对这两张合成图，不是官方视觉评分。

## 5. 共享 preflight 与最终包体

实际执行：

```text
python3 bohrium/helpers/preflight_pkg.py outputs/v3/submission --smoke --json work/preflight-v3.json
```

最终 `work/preflight-v3.json`：

- `ok=true`，`errors=[]`，`warnings=[]`；
- **24 个文件，144,398 bytes，最大单文件 50,426 bytes**；
- `work_initially_empty=true`，smoke `exit_code=0`；
- SVG smoke `canvas_locked=true`、`non_target_preserved=true`，结果 synthetic/partial，核心 `outputs` 有效。
- smoke 验证无 Pillow 的 SVG 路径；PNG 能力由上述 Windows 实测覆盖，不把 SVG smoke 当作栅格证据。

## 6. 当前 trace 与 CLI validate

最终 trace：`work/traces/v3.jsonl`，由当前任务、实现说明和最终 13 项测试的实际命令/输出组成。

实际执行：

```text
playground trace validate --trace work/traces/v3.jsonl
```

结果保存为 `work/trace-v3-validation.json`：`jsonl_events=93`、`usable_events=93`、`valid=true`。角色计数 user 1、assistant 60、tool 32；**93/93 `reused:false`**。

最终 trace **57,937 bytes**，SHA-256：

`a5d9a3c59fc1e7fac8760454c8ccbe614233784f3800414bc43189855b9091aa`

汇总机器证据另见 `work/v3-artifact-summary.json`。

## 7. 依赖与剩余限制

- Pillow 是 PNG 绘制的新增可选依赖，版本已固定且实测；本地字体必须另行提供并绑定哈希。官方 Harness 是否预装这些资源仍未知。
- 初步换行/字号仍用原有 Unicode 宽度估计；实际 glyph 边界检查能拒绝溢出，但不保证所有复杂排版都美观。
- 内置 PNG 不支持非零旋转、任意外部掩膜、富文本、多字体自动 fallback 或 RGB/RGBA 以外模式；缺 glyph 不静默替换。
- 目标框是允许修改区，框内背景/图形可能被清理；protected regions 与最终视觉检查仍必要。目标外 0 变化不证明框内科学关系一定正确。
- JPEG 本轮明确拒绝，未实现无损 JPEG 局部 patch；WebP 等也未实现。不能用生成式整图绕过。
- 合成结果全部 partial，不是官方成功案例；未提交、未 dry-run、未执行 Git，v3 无 attempt/bundle/分数，v2=97 仍为冠军。
