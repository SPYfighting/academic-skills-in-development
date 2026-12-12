# CHANGELOG

## localized-image-version-editor-v1.0.0 — 2026-12-12

- 建立 G03 v1 基线，Skill slug 为 `localized-image-version-editor`。
- 相对仅记录版本信息的 v0，只新增“指定底图版本 vs 实际载入版本”的编辑前强制门禁；正确版本放行，错误/篡改版本诚实失败。
- 保留局部目标与保护范围、真实 Harness 图像工具请求/返回记录、不可变父—子版本链、前后对照、视觉复核和动态 `result.json`。
- 增加仅限显式合成 SVG 的 deterministic mock；无模型调用且始终 `partial`，禁止用于正式案例。
- 增加合成 example、标准库脚本、动态 contract、包审计、真实 JSONL trace 和共享 preflight smoke。

### 2026-12-13 首轮审核修复（不 Git、不提交）

- 首轮审核修复：失败 `result.json` 始终补齐动态契约全部必填字段，未产生的图片、对照和版本等值为显式 `null`，不受权威字段写入保护影响。
- 视觉复核强制绑定当前请求清单与候选图 SHA-256、底图路径/SHA-256、实际/要求/新版本和候选路径，并精确覆盖全部保护区域；空列表、假 hash、漏区域和错版本均失败。
- 新增同一错误底图的端到端 record-only v0 vs enforce v1 合成对照；新增通用 `--artifact DEST=@role` 与 `DEST=SOURCE` 精确路径/安全复制适配，覆盖底图、说明、复核、计划、版本链和其他产物。
- 本地 **16/16** 项回归通过；共享 preflight 审计 **16 文件、85,642 bytes、最大单文件 41,355 bytes**，0 错误/0 警告且 smoke 通过；当前 trace **156 events / usable 156**，`valid=true`。无官方模型、隐藏案例、分数、Git 或平台提交声称。

### 2026-12-13 第二轮唯一 high 修复（不 Git、不提交）

- 参照 G04，`finalize` 的 required-files 预检查只排除本轮随后写入的精确顶层路径 `result.json` 与 `qa.json`；不泛化到其他核心产物。二者仍实际写入、列入 `result.outputs`，并保持 result/QA 状态一致。
- 新增空输出目录且 `required_files` 同时含 result/QA 的首次成功正例，以及额外核心文件缺失时首次和二次均为 failed 的反例，消除首次失败和二次顺序依赖。
- 本地 **18/18** 项回归通过；共享 preflight 审计 **16 文件、87,610 bytes、最大单文件 41,676 bytes**，0 错误/0 警告且 smoke 通过；当前 trace **174 events / usable 174**，`valid=true`。无官方模型、隐藏案例、分数、Git 或平台提交声称。
