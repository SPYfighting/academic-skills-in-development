# G03 v1 本地验证记录

## 1. 范围与真实性边界

- Skill slug：`localized-image-version-editor`；计划 tag：`localized-image-version-editor-v1.0.0`；正式包：`outputs/v1/submission/`。
- 本轮验证日期：2026-12-13；Windows 主机中的 WSL Linux，Python 3.12.3，Playground CLI 0.1.61；实现与测试仅使用 Python 标准库。
- 全部图像产物来自显式 `synthetic: true` 的自制 SVG fixture。没有调用官方生图模型，没有运行官方/隐藏案例，没有平台分数。
- 本轮完成第二轮唯一 high 的小范围修复、全部实跑回归、当前运行 trace 重建与校验、共享 preflight smoke 和包审计；**未执行 Git、dry-run、平台提交或公开链接未登录验证**。

## 2. 单一变量与历史首轮审核修复

首版唯一实验变量保持不变：record-only v0 只记录要求版本与实际载入版本不一致，enforce v1 在编辑前强制拦截。官方 CLI 不提供关闭门禁的参数；`G03_TEST_RECORD_ONLY_V0=1` 只供显式合成端到端消融测试，非合成输入忽略它。

正确版本继续进入既有局部目标/保护范围、真实 Harness 工具请求与返回记录、不可变父—子链、前后对照、视觉复核和动态 result 流程。SVG mock 仅接受显式合成输入，记录 `tool_invoked: false` / `synthetic: true`，最终始终为 `partial`。

首轮四项修复：

1. **失败结果完整**：`failure_result` 不再用权威字段防覆盖逻辑阻止内部补键。所有 `output_contract` 必填字段（含 dotted 字段）都存在；未产生的 `image_file`、`comparison_file`、`base_version`、`loaded_version` 等显式为 `null`，状态强制 `failed`。已从计划获知的版本仍如实填实际值。
2. **视觉复核强绑定**：运行与复核同时绑定当前 `generation_request` SHA-256；复核还绑定 `request_id`、`case_id`、底图绝对路径/SHA-256、要求/实际/新版本、候选绝对路径/SHA-256。`protected_regions_verified` 必须非空并精确覆盖计划全部区域描述，不能只写 ID 或伪写 `checks.protected_regions=true`。空列表、假/旧 hash、漏区域、错路径和错版本均失败；失败 QA 不把 `protected_regions` 标为 true。
3. **端到端对照**：同一 case、同一错误底图（要求 v1、实际 v0）分别运行完整 record-only v0 与 enforce v1。v0 实际完成 prepare→mock→finalize 并记录不一致；v1 在 prepare 失败，且无计划、候选或工具记录。
4. **任意精确产物路径**：新增重复 `--artifact DEST=@role`（image/base/comparison/notes/review/plan/chain）和 `--artifact DEST=SOURCE`。目标路径经 `safe_relative`/`output_path` 限制在输出目录；外部文件安全复制并进行 SHA-256 复核，已存在不同内容不被覆盖。底图、修改说明、复核、计划、版本链和其他文本/二进制运行时产物均可适配，不再仅限图片与比较图。

### 2.1 第二轮唯一 high：finalize 自身元数据的预检查顺序

参照 G04，仅将精确顶层路径 `result.json` 与 `qa.json` 从 required-files 的写入前缺失列表排除，因为二者由本轮 `finalize` 随后实际写入。没有泛化豁免：其他必需核心文件仍在预检查中，缺失会产生 failed result/QA。成功与失败路径都实际写入 result/QA；`result.outputs` 始终包含二者，测试同时核对文件存在、`qa.status == result.status`、`qa.ok`、`qa.checks.required_artifacts` 和错误列表。正例从空输出目录首次 finalize 即通过；反例在首次与二次 finalize 均仅因 `required-extra.txt` 缺失而失败，排除顺序依赖。

## 3. 合成回归：18/18 通过

从题目目录实际执行：

```bash
export PYTHONDONTWRITEBYTECODE=1
python3 work/run_selftest_v1.py
```

`work/selftest-v1-summary.json`：`test_count=18`、`passed=18`、`failed=0`、`success=true`。

| # | 测试 | 实际验证点 |
|---:|---|---|
| 1 | 正确版本与函数级 v0 对照 | v0→v1 放行；v1 门禁拦截不一致，v0 仅记录；合成结果保持 partial |
| 2 | 错误版本编辑前失败 | 无计划、请求、候选或工具记录；底图 hash 不变；失败契约字段完整 |
| 3 | 早期失败显式 null | 缺底图时所有必填及 dotted 字段存在，未产生图像/对照/版本等值均为 null |
| 4 | 端到端 v0/v1 消融 | 同一错误底图：record-only v0 完整产出并记录；enforce v1 编辑前失败 |
| 5 | 两轮继承 | v0→v1→v2，v2 保留 v1 的 A 颜色并只修改 B；父链和旧图 hash 不变 |
| 6 | 保护复核失败 | B、背景、标签保持；保护复核失败后拒绝交付并写 failed |
| 7 | 复核绑定与完整保护范围 | 当前请求清单/候选/底图 hash、路径和全部版本逐项防 stale；空/漏/错保护区失败；合法复核才使 QA 为 true |
| 8 | 动态契约与权威字段 | 未知字段显式 null/partial，dotted 字段写入，case/status/outputs/image 等不可伪造 |
| 9 | 空目录首次 finalize 的 result/QA 正例 | `required_files` 同时含二者；首次即从空目录实际写入，列入 outputs，required-artifact QA 与双方状态一致 |
| 10 | 其他核心文件缺失反例 | 额外 `required-extra.txt` 缺失时首次和二次均 failed；result/QA 仍写入，不错误豁免其他核心文件 |
| 11 | 精确产物路径与通用适配 | 8 个非默认嵌套路径覆盖图片、底图、对照、说明、复核、计划、链和外部证据；相对链接正确；`..` 逃逸失败 |
| 12 | 双安装路径 | `/skills/weekly-skill` 与缺文件回退 `/app/submission` 均完成 prepare→mock→finalize |
| 13 | 缺失候选异常 | 无可读返回图时产生完整 failed `result.json` 和失败 QA |
| 14 | 缺失视觉复核异常 | 未写复核时失败，且不发布编辑图 |
| 15 | 正式 mock 禁区 | `synthetic: false` 输入拒绝 mock，无候选或运行记录 |
| 16 | 不可变链 | 重复新版本和已注册底图内容变化均拦截，旧版本不被覆盖 |
| 17 | 包审计 | slug、frontmatter、唯一 smoke、tag、UTF-8 文本、数量和大小通过 |
| 18 | 包审计负例 | 加入 PNG 后按非文本文件拒绝 |

## 4. 共享 preflight 与包审计

从比赛根目录实际执行：

```bash
python3 bohrium/helpers/preflight_pkg.py \
  "题目/2026-12学术效率-科研绘图-局部修改与连续版本保护/outputs/v1/submission" \
  --smoke --json \
  "题目/2026-12学术效率-科研绘图-局部修改与连续版本保护/work/preflight-v1.json"
```

最终 `work/preflight-v1.json`：

- `ok: true`；`errors: []`（0）；`warnings: []`（0）；
- 文件数 **16**；总大小 **87,610 bytes**；最大单文件 **41,676 bytes**；
- `smoke.ok: true`，`work_initially_empty: true`，退出码 0；
- 在只读 Skill 副本和空工作目录中完成标准库 prepare→synthetic mock→finalize；
- smoke `result.json` 为 `synthetic-localized-001`、`status: partial`，核心字段 `artifacts, outputs` 有效。

`work/run_selftest_v1.py` 还分别执行正式包审计与添加 PNG 的负例审计；两者均按预期通过/拒绝。独立正式包审计已另存 `work/package-audit-v1.json`：`ok=true`、`file_count=16`、`total_bytes=87610`、`max_file_bytes=41676`，`errors=[]`、`warnings=[]`，与共享 preflight 一致。

## 5. 当前运行 JSONL trace 与校验

`work/run_selftest_v1.py` 在本轮实际执行时逐事件重建 `work/traces/v1.jsonl`，不是复用旧轨迹。逐行解析确认：所有记录均含有效 JSON，包含 `user`、`assistant`、`tool` 三种角色，且所有记录均为 `reused: false`。

实际执行：

```bash
playground trace validate --trace work/traces/v1.jsonl
```

`work/trace-validate-v1.json`：`valid: true`，`jsonl_events: 174`，`usable_events: 174`。

## 6. 数字一致性与交付核对

- 测试：`work/selftest-v1-summary.json`、本记录、根 `README.md`、包内 `README.md` / `SUBMISSION.md` 及 `CHANGELOG.md` 的第二轮当前摘要均为 **18/18**；CHANGELOG 的首轮 **16/16** 保留为历史记录。
- 包：上述当前摘要均为 **16 文件 / 87,610 bytes / 最大 41,676 bytes**，与 `work/preflight-v1.json` 一致。
- 轨迹：上述当前摘要均为 **174 events / usable 174**，与 `work/trace-validate-v1.json` 一致。
- 正式包包含合法 frontmatter、唯一 smoke、SUBMISSION 三部分、MIT LICENSE、NOTICE、固定计划 tag 的 GITHUB_URL、3 个标准库脚本、真实工具/视觉复核 references、plan schema 和显式合成 example。

## 7. 剩余风险

1. 官方 Harness 图像工具名称、schema、返回格式和 `environment/resources.yaml` 未获得；真实模型调用与复杂材质/形状/素材替换效果未验证。
2. 本地 mock 只支持 SVG 元素重着色和结构保护检查，不证明像素级融合、复杂边缘、光栅图保护或 Agent 实际视觉复核质量。
3. 通用 artifact adapter 已用合成非默认路径验证，但实际隐藏案例的包装、固定格式和额外字段仍以真实契约为准；未知字段保持 partial，不能猜测成功。
4. `GITHUB_URL.txt` 使用计划中的不可变 tag；本轮遵守“不 Git、不平台提交”，所以公开地址是否存在及无需登录可访问尚未验证，不声称获得 GitHub 加分。
5. trace validate 和共享 smoke 均为本地技术检查，不等于 dry-run、Harbor 评分、官方模型效果或平台提交成功。
