# SUBMISSION

## 好任务

本 Skill 面向科研插图的局部对象/区域修改与连续多轮继承：每轮输入实际底图、指定底图版本、目标、颜色/材质/形状/素材修改、保护范围和动态输出契约；期望产出真实修改图、前后对照、修改记录、视觉复核、不可变版本链及 `result.json`。它处理“只改 A 却误动 B”和“第二轮应从 v1 却误载 v0、丢失已确认修改”两类常见失败。它不发现或补造科学细节，不承担 G04 成组文字翻译/排版，也不接受纯建议或 mock 作为正式图。

## 好作品

`SKILL.md` 是唯一 Agent 入口，规定每个 shell 的 `/skills/weekly-skill` → `/app/submission` 回退和唯一 `# preflight-smoke` 块。`scripts/versioned_image_skill.py` 在编辑前强制比较要求版本与实际载入版本，并校验已注册内容 SHA-256；正确版本才生成局部目标/保护计划与真实工具请求。真实 Harness 工具调用后，`record-run` 记录实际返回图及当前请求 SHA-256，`finalize` 检查图像、当前请求/候选/底图及版本绑定的复核、全部精确保护区域和继承，保存不可变父—子版本链、对照、说明、QA 和动态结果。通用 `--artifact DEST=@role` / `DEST=SOURCE` 适配器支持底图、修改说明、复核、计划、版本链及任意实际产物的精确嵌套相对路径与安全复制。契约要求顶层 `result.json` / `qa.json` 时，仅这两个本轮即将生成的文件从预检查缺失列表排除；finalize 仍实际写入二者、列入 `result.outputs` 并保持 result/QA 状态一致，其他核心产物缺失仍失败。失败结果补齐全部契约必填字段，未产生的权威字段也为显式 `null`。`scripts/contract.py` 处理案例字段/路径与 dotted override；`scripts/package_qa.py` 审计文本包。`references/` 和 `schemas/` 分别说明真实工具/视觉复核与计划结构；`examples/` 仅为显式合成输入。

v0 对照只记录版本不一致；v1 唯一新增变量是强制门禁。官方流程没有关闭门禁的开关。本地 SVG mock 要求 `synthetic: true`，记录 `tool_invoked: false`，即便结构 QA 通过也只能输出 `partial`。

## 好效果

本地实际执行 `work/run_selftest_v1.py`，**18/18** 项合成测试通过：正确版本放行、错误版本在计划/候选/工具记录产生前失败、同一错误底图上的端到端 record-only v0 与 enforce v1 对照可区分、v0→v1→v2 继承 A 的修改且只改 B、保护元素保持不变且复核失败会拒绝交付、失败结果所有必填/权威字段显式存在且未产生值为 null、候选/请求/底图假 hash 与错版本及保护区空列表/漏项均被拒绝、动态未知/dotted 字段和权威字段防覆盖、空输出目录且 `required_files` 同时含 `result.json` / `qa.json` 时首次 finalize 即实际生成二者并通过一致性检查、其他核心文件缺失时首次和二次 finalize 均为 failed、任意生成/外部产物的非默认精确嵌套路径与安全复制、两个安装路径完整流程、缺失候选/视觉复核产生 failed 结果、非合成输入禁用 mock、重复版本/底图内容变化被拦截，以及文本包和二进制负例审计。

统一共享 preflight 最终审计 **16 个 UTF-8 文本文件、87,610 bytes、最大单文件 41,676 bytes、0 错误、0 警告**，并在只读 Skill、空工作目录中实际运行唯一标准库 smoke，`smoke.ok=true`；证据为 `work/preflight-v1.json` 与 `work/v1-验证记录.md`。当前运行生成的真实 JSONL trace 为 `work/traces/v1.jsonl`，共 **174** 个事件、usable **174**，`playground trace validate` 为 `valid=true`。以上只证明合成实现行为；未调用官方生图模型、未运行隐藏案例、未获得或声称平台分数，真实工具 schema、复杂边缘融合和官方动态契约仍需运行时验证。
