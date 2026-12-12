# v1 定向修复验证记录：学术 PPT 模板与格式适配

- 日期：2026-12-13（Asia/Shanghai）
- 对象：`outputs/v1/submission`
- slug / tag：`slide-template-layout-adapter` / `slide-template-layout-adapter-v1.0.0`
- 范围：本地授权合成样例。未运行官方固定三案或基础 Agent 对照，未执行 Git、dry-run 或平台提交，无官方分数/效果声称。

## 1. 单变量与本轮修复

相对 v0 安全源稿保留骨架，v1 唯一实验变量仍是 **真实 `slide→layout→master` 与 placeholder `idx/type` 映射驱动整册适配**。两轮均只修既有图片放置/结果交付门，不增加叙事生成、科研改写、图表重绘或视觉模板生成变量。

1. `adapt_deck.py::contain` 改为读取 `shape.image.size` 的原生像素宽高，计算 contain 缩放。placeholder `insert_picture` 后清除裁切并按原生比例重放；fallback `add_picture` 只传 left/top，不再先强制 width/height 拉伸。
2. 保存重开后，对每个映射图片比较原生像素宽高比和最终 EMU 显示宽高比；要求零裁切、相对误差 ≤ **1%**。超差进入 `aspect_ratio_ok=false`、核心 `failed`，不会被结果组装掩盖。
3. `build_result.py` 将每条 `adaptation_report.json.limitations` 汇总进结果 `limitations` 和 `uncertainties`。长期适用边界保持可见；未解决 warning/render/动态必填仍决定 `partial`，核心/比例失败决定 `failed`。
4. 第二轮修复重复输出目录：`adapt()` 在读取映射和开始适配前删除本次输出目录中的 `presentation.pptx`、`presentation.tmp.pptx`、`presentation.candidate.tmp.pptx`；异常或非零核心结果再次清理。源稿、目标模板和父版本不删除。wrong idx/type 回归预置三类陈旧 PPTX，失败后均不存在，源字节不变，失败结果 `outputs` 不含 `presentation.pptx`。

## 2. 环境与最终自测

| 项目 | 实际观察 |
|---|---|
| OS / Python | Windows x64 / Python 3.9.13 |
| python-pptx | 1.0.2 |
| PyMuPDF / Pillow | 1.26.5 / 9.2.0 |
| 真实渲染器 | LibreOffice 26.2.4.2，build `0229ac93fcf0d7cbc6376066c6f35021cef002dc` |
| trace CLI | WSL Ubuntu-24.04 中 Playground CLI 0.1.61 |

实际命令：

```powershell
python -B work/run_selftest_v1.py
```

最终 `work/v1-selftest-result.json`：

```json
{"success":true,"synthetic":true,"official_score":false,"test_count":11,"passed":11,"failed":0,"failures":[]}
```

11 项实际覆盖：

1. **正向整册 6/6 页**：真实继承链、idx/type、内容/数字/图片 hash/备注保持，原生比例 QA 通过，真实 PPTX/PDF/PNG 与动态结果完成。
2. **缺 placeholder fallback**：删除 BODY/OBJECT/PICTURE 槽位后，6 个可编辑 fallback 带原因，图片原生比例 QA 通过，真实渲染，结果 `partial`。
3. **原生比例负例**：放置后故意将宽度增加 25%，重开 QA 测得相对误差 0.249999773557717 > 0.01，`aspect_ratio_ok=false`，适配和结果均 `failed`，最终/临时 PPTX 均清理。
4. **不可解决溢出**：不删字、不隐藏，达到最小字号仍溢出时保留来源并标 `partial`。
5. **错误 idx/type + 重复输出目录陈旧稿**：预置最终稿和两个候选临时稿，标题改指正文 idx 后拒绝适配；三类 PPTX 全清理、源稿字节不变，失败结果 `outputs` 不含陈旧接受版。
6. **科学内容变化**：12.5% 期望被篡改为 99.9% 时核心失败。
7. **渲染失败/缺渲染器**：保留 PPTX、清除陈旧 PDF/PNG，结果 `partial`，权威字段 override 不能伪造成成功。
8. **核心产物缺失**：删除 adaptation map 后结果 `failed`。
9. **动态嵌套契约**：JSON Schema 必填缺失 `partial`，真实填值后 `success`。
10. **双安装路径**：无关 cwd 下两个安装副本 preflight 和诚实失败结果通过。
11. **共享 preflight/二进制拒收**：正式包 0 error；伪 PPTX 副本被拒绝。

正向测试还逐条断言 adaptation report 的两条长期 limitations 均出现在结果 `limitations` 与 `uncertainties`，且两者一致。

## 3. 最终真实渲染、原生比例 QA 与看图

### 正向 placeholder 路径

目录：`work/selftest-v1/positive/output/`

| 产物 | 最终实测 |
|---|---|
| `presentation.pptx` | **51,030 bytes**；SHA-256 `d1385ee960c8b7f22abf1b6d9b76774ee95ad23c69ce6d3fdeb0af52c85df188`；6 页可重开，备注保持 |
| `presentation.pdf` | **81,078 bytes**；SHA-256 `47c5aa9ccbbd0ab38baa7af69811224400f3f1f2d9c78d2d99e180d4e752cfd1`；6 页真实导出 |
| `slide-01.png`…`slide-06.png` | **31,481 / 47,583 / 54,477 / 47,073 / 45,909 / 44,468 bytes**；均 1440×810、非空 |
| `adaptation_report.json` | 继承链、idx/type、内容、bounds、aspect 均 true；0 fallback、0 overflow |
| 第 4 页比例 | 原生 1000×560，原生比 1.7857142857142858；显示比 1.7857140651536205；相对误差 **1.2351397256082918e-07**，crop 全 0 |
| `result.json` | 技术状态 `success`；两条 adaptation 长期限制已进入结果 limitations/uncertainties |

实际打开本轮正向 **6/6 PNG**：封面至末页色条/页脚一致；第 3 页长标题、12.5%、n=3、来源和不确定性完整；第 4 页图未见拉伸、裁切或遮挡；其余页未见明显越界。

### 缺槽位 fallback 路径

目录：`work/selftest-v1/missing-placeholder/output/`

- PPTX：**49,571 bytes**；SHA-256 `2cb2ba1e38ff7de07d6eeb226967949e7bb8d46f19091c8c835f4f7cc3ff5df9`。
- PDF：**54,419 bytes**；SHA-256 `acd525d45be7e159db2fff7ca04774cf0ed6583dc6c767630c8da49f03955971`。
- PNG：**31,481 / 34,377 / 42,256 / 51,581 / 34,253 / 33,853 bytes**；均真实 1440×810。
- 第 4 页原生 1000×560；相对误差 **2.4668592866206037e-07**，crop 全 0，`aspect_ratio_ok=true`；`fallback_count=6`，结果 `partial`。

实际打开本轮 fallback **6/6 PNG**：第 4 页标题两行、正文和图完整，图未见拉伸；其他页未见明显裁切。fallback 页标题/正文较紧凑，正式模板仍需人工复核。

本轮最终正向 6 张、fallback 6 张 PNG 均已逐张打开（合计 **12/12**），上述文件大小/hash 按本轮产物重新计算。观察仅适用于 LibreOffice 和本合成样例，不认证科研质量或 PowerPoint 完全一致。

## 4. 最终 trace、共享 preflight 与包体

### Trace

```powershell
wsl -d Ubuntu-24.04 -- bash -lc 'playground trace validate --trace "/mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-学术汇报-学术PPT模板与格式适配/work/traces/v1.jsonl"'
```

最终：`jsonl_events=138`、`usable_events=138`、`valid=true`。角色为 **user 1 / assistant 80 / tool 57**；逐行脚本确认 **138/138 `reused:false`**。机器记录：`work/trace-validate-v1.json`。

### 唯一 preflight-smoke

```powershell
python -B outputs/v1/submission/scripts/preflight.py --package outputs/v1/submission --smoke --report work/preflight-v1.json
```

最终：`status=passed`、`error_count=0`、`warning_count=0`。

- **18 个 UTF-8 文本文件，105,858 bytes**；单文件 <500 KiB，总量 <2 MiB。
- 无符号链接、缓存、二进制 PPT/PDF/PNG 或正式输出答案层。
- 逐文件大小/SHA-256 见 `work/preflight-v1.json`。
- 计划 GitHub tag 未推送、未匿名验证；未 Git、未 dry-run、未提交。

## 5. 风险与结论

1. 未在官方 3 案、3 重复或基础 Agent/Skill Agent 对照上运行，不能推断分数或增益。
2. 复杂 OLE、SmartArt、动画及部分 chart 关系只能在可保持 OPC 关系时复制；失败显式记录。
3. 文本适配是保守几何估计；LibreOffice 与 PowerPoint 字体/换行可能不同，正式运行仍需逐页看图。
4. 原生/显示比例 QA 防止几何变形，不证明图像科研语义正确；内容保持检查也不证明原始科研内容本身正确。

最终状态：**11/11 通过；正向/fallback 各 6 页真实 PDF/PNG，12/12 看图；比例超差负例失败且清理 PPTX；陈旧稿+wrong idx/type 回归通过；trace 138/138 有效；preflight/包审计 0 error；包体 105,858 bytes**。
