# localized-image-version-editor

G03 局部修改与连续版本保护 Skill，计划发布标签 `localized-image-version-editor-v1.0.0`。它让 Harness Agent 在真实图像编辑前核对“指定底图版本”与“实际载入版本”，不匹配即诚实失败；匹配才进入局部目标/保护范围、真实图像工具、不可变版本链、前后对照、视觉复核和动态 `result.json` 流程。

## 适用范围与边界

输入为实际底图、每轮明确版本、目标对象/区域、颜色/材质/形状/素材修改、保护范围及案例 `output_contract`。输出为真实返回的新版本图片、不可变底图副本、前后对照、修改记录、视觉复核、QA、版本链和结果元数据。

本包不发明科学信息，不处理 G04 成组文字/语言排版，不把提示词或 mock 当正式图片。脚本仅使用 Python 标准库；真实图像生成/编辑由运行环境中的 Harness 工具完成，工具名和 schema 必须现场发现。本地 mock 只接受 `synthetic: true` 的 SVG 重着色 fixture，结果始终 `partial`。

## 快速开始

每个 shell 先设置 `SKILL_DIR=/skills/weekly-skill`；缺少 `scripts/versioned_image_skill.py` 时回退 `/app/submission`。随后按 `SKILL.md` 执行：

1. `prepare`：显式传入要求版本、实际载入版本、实际底图和新版本，先生成门禁记录与编辑计划。
2. 调用真实 Harness 图像工具，再用 `record-run` 记录实际返回图和来源。
3. 打开底图与返回图，按 `references/visual-review.md` 写真实复核；复核必须绑定当前请求/候选图/底图的路径、SHA-256 与版本，并逐项覆盖计划中的全部保护区域描述。
4. `finalize`：生成对照、说明、QA、不可变链及满足动态契约的 `result.json`。非默认精确路径用重复 `--artifact 'DEST=@image'`（另支持 `@base/@comparison/@notes/@review/@plan/@chain`），其他实际产物用 `--artifact 'DEST=SOURCE'` 安全复制；失败结果的必填字段不会缺键，未产生值为 `null`。若契约把本轮顶层 `result.json` / `qa.json` 也列为 `required_files`，预检查只延后这两个随后实际写入的文件；二者仍列入 `result.outputs` 并参与状态/QA 一致性核对，其他核心产物缺失仍为 `failed`。
5. 下一轮从案例指定版本重新 `prepare`，不得默认选“最新图”。

`examples/minimal_case/` 与 `SKILL.md` 的唯一 `# preflight-smoke` 块提供可重复合成示例。正式包不包含预制 `result.json`、二进制图或隐藏案例答案。

## 本地验证

`work/run_selftest_v1.py` 的 **18 项**合成回归覆盖正确/错误版本、函数级与同一错误底图端到端 record-only v0/enforce v1 对照、两轮继承、失败结果全部必填字段显式 null、当前候选/请求/底图 SHA-256 与版本绑定的视觉复核、保护区空列表/漏项拒绝、动态契约、空输出目录首次 finalize 同时生成契约要求的 result/QA、其他核心文件缺失时首次和二次均失败、非默认精确嵌套产物路径与通用安全复制适配、双安装路径、异常结果、mock 禁区、不可变链和包审计。验证记录与当前运行生成的真实 JSONL trace 保存在题目 `work/`；这些只证明本地实现行为，不是官方模型效果、隐藏案例或平台分数。

本轮最终数字：**18/18 tests；16 个包文件、87,610 bytes、最大单文件 41,676 bytes；174 个 trace events（usable 174）**。共享 preflight 为 0 错误、0 警告且 smoke 通过，Playground trace validate 为 `valid=true`。

## 文件分工

- `SKILL.md`：Agent 执行契约与唯一 smoke 块。
- `scripts/versioned_image_skill.py`：版本门禁、局部计划、真实调用记录、合成 fixture、不可变链、QA/result。
- `scripts/contract.py`：动态字段、 dotted override、路径与产物契约。
- `scripts/package_qa.py`：UTF-8 文本包、数量/大小、frontmatter、路径和发布标签审计。
- `references/`：真实工具调用与视觉复核规则。
- `schemas/`、`examples/`：计划结构和合成输入。

许可证为 MIT；内部复用与 ComfyUI/OpenCV 纯方法参考边界见 `NOTICE.md`。
