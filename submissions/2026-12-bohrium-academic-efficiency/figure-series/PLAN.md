# G01 首次提交基线：方案地图

日期：2026-12-09。范围仅限 `challenge-c6011c12` / `ARMI:2612.000021v1`。本文记录首次基线的调研、选择、失败模式和可检验假设；没有平台提交、分数或模型效果结论。

## 1. 题面与执行事实

- 提交物是可加载文本 Skill，入口 `SKILL.md`，frontmatter 必须有合法 `name`、`description`；根目录还需 `SUBMISSION.md` 和 `GITHUB_URL.txt`。
- 评分来自 Harbor 外部 verifier，官方 DeepSeek Harness 读取 Skill 后，在 `/input/case.json` 与 `task.md` 组织的隐藏案例上实际调用生图模型。
- 运行结果目录是 `/app/output`，必须有含 `case_id` 且满足案例 `output_contract` 全部字段的 `result.json`。
- 评分观察点：指定对象/素材/数量；系列对象画法、图标、配色和字体一致性；科学内容、布局方向、节点数及指定部分保护；实际图稿、可复用配置与结果契约。
- 运行参考预算：64 次模型请求、900 秒、单次响应含推理不超过 16384 tokens。文本资源最多 50 个、单文件不超过 500 KB、总计不超过 2 MB，不含符号链接。
- 提交包不得包含 PNG 等二进制；运行期 Agent 生成的 SVG、PNG 和 `result.json` 不受提交包文本限制。基线因此只放手写合成 SVG，不放正式答案或 PNG。
- 公开数据包因无 Vouch 凭据不可得；未重试认证、未访问隐藏数据、未编造案例结构。脚本按 `output_contract` 发现而不是假设公开包 schema。

## 2. 实际阅读的开源项目/规范

### 2.1 W3C SVG 2

- URL：https://www.w3.org/TR/2026/CR-SVG2-20261006/
- 版本：W3C Candidate Recommendation Snapshot，2026-10-06；读取的是该日期版本及当前页面指向的同一版本信息。
- 许可证：W3C Software and Document License（2023），https://www.w3.org/copyright/software-license/ 。
- 实际内容：SVG 是基于 XML 的二维矢量/混合图形语言，支持样式和不同分辨率；规范目录明确涵盖 `text`/`tspan`、字体、元素级 `style`/`class` 和 `image`。
- 复用：采用 XML 可解析性、实时文本、viewBox、矢量结构和样式声明作为 QA 基础。
- 不复制：不复制规范正文或测试代码；最终科学内容不依赖 SVG 脚本。

### 2.2 Anthropic `canvas-design` Agent Skill

- 项目：https://github.com/anthropics/skills
- 阅读文件：https://github.com/anthropics/skills/blob/ef740771ac901e03fbca3ce4e1c453a96010f30a/skills/canvas-design/SKILL.md
- 确认的 path commit：`ef740771ac901e03fbca3ce4e1c453a96010f30a`（通过 GitHub 公共 API 查询该路径最新提交并固定读取）。
- 许可证：该 Skill 目录 `LICENSE.txt` 为 Apache License 2.0；同时读取了固定 commit 的许可证页面。
- 实际内容：先形成跨画布的视觉哲学，再在画布上表达，最后对实际产物做精修；强调颜色、材质、尺度、节奏、构图、视觉层级与避免重叠。
- 复用：把“系列视觉哲学”转成可机检样式令牌，把“实际画布检查”转成逐图 PNG 视觉复核门。
- 不复制：该 Skill 偏自由艺术创作，不含科学语义/资产身份/节点保护，不能原样用于本题；未复制其提示词或代码。

### 2.3 Rougier Scientific Visualization: Python + Matplotlib

- 项目：https://github.com/rougier/scientific-visualization-book
- 确认的仓库 commit：`62fa569f30333c817c13e4dc757877c1192fd15a`（GitHub 公共 API）。
- 许可证：项目 `LICENSE.txt` 明确书籍为 CC BY-NC-SA 4.0，代码为 BSD-2-Clause。
- 实际内容：README 描述 Matplotlib 对象模型、颜色与字体、默认样式、figure layout、图表装饰等章节。
- 复用：显式记录颜色、字体、线宽和布局，而非以“高级感”等模糊词作为配置。
- 不复制：未纳入书籍或代码，避免把非商业/相同方式共享材料混入本 MIT 包；本题核心是模型生图和对象复用，不是 Matplotlib 数值图。

### 2.4 自有科研示意图 Skill（只读参考）

- URL：https://github.com/SPYfighting/academic-skills-in-development/tree/main/skills/source-bound-schematic
- 本地只读参考路径：另一题 `科研示意图生成与编辑/work/academic-skills-in-development/skills/source-bound-schematic/`。
- 版本：读取本地文件日期 2026-12-09；未确认对应 commit，因此不记录 commit。
- 许可证：仓库 MIT License。
- 实际阅读：`scripts/discover.py`、`qa.py`、`svg_inventory.py`、`SKILL.md`、`NOTICE.md`。
- 复用：输入发现、SVG 实时文本/语义 id/箭头结构检查、结构与视觉 QA 分离的思想。
- 差异：本题实现完全新写，核心是资产—对象—画稿映射、显式系列样式、替换/新增继承、逐图真实模型记录和动态结果契约；未复制其科研数据/证据链、图表渲染器、PPT/PDF 流程或答案。

## 3. 方案族比较

| 方案族 | 依赖与适用 | 对评分维度的匹配 | 主要风险/失败模式 | 决策 |
|-|-|-|-|-|
| A. 提示词建议 + 整套自由重绘 | 实现最少；适合无保护要求的创意图 | 可能得到统一视觉，但对象数量、文字、方向和科学含义漂移；可能只给建议不实际交付 | 漏节点、改字、箭头反向、素材近似替代、无 SVG/result；直接触及本题核心失败 | 否决 |
| B. 纯确定性模板/SVG 渲染 | 可复现、可编辑，适合结构完全已知且不要求模型调用的图 | 结构 QA 强，视觉风格可控 | 不满足“指导 AI 调用生图模型”的核心；隐藏布局/素材适配差 | 否决为完整方案，仅保留 QA 辅助 |
| C. 每图模型生成 + 位图直接交付 | 使用 Harness 生图工具；适合概念草图 | 有实际模型输出，风格可统一 | PNG 不可编辑，模型文字错误难修，SVG 可能只是位图包装；最终 SVG/PNG 可能不一致 | 否决直接交付，保留模型草稿作为视觉基础 |
| D. 保护映射/样式令牌 + 每图真实模型编辑 + 可编辑重建 + QA | 需要 Agent 读取/写 SVG、环境模型工具与 PNG renderer；适合本题新增/替换/统一 | 同时覆盖素材对应、视觉一致、内容保护、可复用配置和契约；每个检查可追溯到配置 | 依赖 Agent 真正调用模型并写语义标注；自动 QA 不能理解科学语义；900 秒内多图重建有预算风险 | **选为首次基线** |
| E. 整系列一次模型调用 + 后处理 | 请求少，适合画稿很少且工具支持多图输入 | 系列风格可能更一致，请求预算低 | 单图保护难、跨图文字和节点错误相互污染、失败重试成本高；不易扩展替换 | 留作后续单变量探索，不进首版 |

选择 D 不是因为实现最简单，而是它唯一同时保留“真实模型生图”“科学内容可控”“可编辑交付”和“新增替换复用”四条核心链。

## 4. 基线设计与评分对应

| 题面观察点 | 基线机制 | 可观察证据 | 剩余失败模式 |
|-|-|-|-|
| 指定对象/素材/数量 | `assets → objects → figures.nodes`；节点 id/object id；显式 `node_count` | schema/引用检查、SVG `data-node-id` 计数与身份、逐图模型记录 | 视觉上相似但语义错误的素材仍需 Agent 判断；手写记录可被错误填写 |
| 画法/图标/颜色/字体统一 | `style_token`、`render_token`、palette/typography/object_styles/version | 节点映射、实际 fill、字体声明、style version 检查 | CSS 覆盖、字体缺失、图标几何视觉差异不能完全自动识别 |
| 科学内容/布局/节点保护 | statements、protected_text、orientation、nodes/edges/source/target/directed | 精确文本、节点数、方向属性、marker-end 检查 + 最终 PNG 人工复核 | statements 本身可能录错；语义和视觉保真不能由 XML 属性证明 |
| 新增/替换沿用 | `operation`、`inherits_from`、统一 `style.version`、稳定对象映射 | add/replace 必须有已存在父图，replace 必须有 source | 错误选择父图；替换时错误继承已废止科学内容 |
| 可编辑 SVG + PNG | 禁止 image/script/foreignObject，实时文本；PNG 从最终 SVG 导出 | XML、图层、文本检查；PNG 签名/chunk CRC/IHDR/IDAT/IEND | 未做像素一致性、完整重叠/剪裁检测；renderer 可用性依赖环境 |
| 实际 result 与案例契约 | 发现原始 contract、组装真实 runs/figures/config、必需文件和字段 QA | `result.json`、`qa.json`、文件路径检查 | 未见过隐藏 contract；特殊字段语义可能需 `--field`；不支持任意 JSON Schema |
| 真实性 | synthetic 强制 partial；真实运行禁用 allow-synthetic；视觉复核状态门 | runs、limitations、QA guard | 生成记录是审计信息而非密码学证明，仍要求 Agent 诚实 |

## 5. 首次假设卡

- **基线版本**：新 Skill `consistent-scientific-figure-series` v1；无先前冠军、无提交 commit、无平台 attempt。
- **唯一核心假设**：先生成可机检的资产/内容/样式契约，再要求每图真实模型调用和可编辑重建，比自由重绘更能减少对象遗漏、文本/方向改变、节点数变化与新增图风格漂移。
- **对应评分点**：对象素材数量、系列一致性、内容保护、实际交付与配置复用；不预设分数权重。
- **首次预期行为**：Harness 能发现真实案例契约；对每个变更图产生模型记录、SVG/PNG、映射和样式；QA 能拒绝缺节点、改字、反边、错令牌、缺 PNG/字段；真实结果只有在视觉复核后才标 success。
- **本地验证**：至少两张画稿的合成系列，实际跑发现、schema、SVG/PNG/result QA；故障注入必须失败。已完成 3 图、100 项正向检查和 8 项负向/保护测试，详见 `work/test-results/summary.json`。
- **不能由本地验证推出的结论**：隐藏案例通过率、模型视觉质量、科学语义准确率、Harbor 分数和 GitHub 附加分。
- **首次平台验证重点（仅未来获准提交时）**：Agent 是否确实调用环境模型、能否在预算内完成可编辑重建、隐藏 `output_contract` 是否被完全满足。当前没有分数预期数字。
- **主要风险**：Harness 工具名/返回字段不同；复杂参考图难以保持文字；语义标注不完整；PNG renderer 缺失；未知必需字段无法自动推断。
- **失败判定**：没有真实生成记录、只返回建议、任一必需图/字段缺失、保护项改变未修复、QA 仍失败却声称 success。
- **回滚/下一轮**：保留此 v1 作为结构基线。若失败来自模型草稿语义漂移，仅调整模型调用/修复策略；若失败来自契约，仅调整发现/result 映射；若来自视觉不一致，仅调整样式/视觉 QA。一次只改一类变量，不并行提交。
- **提交动作**：本次仅准备基线，不建平台提交、不 dry-run、不 git push；公开链接是否已部署也未声称验证。

## 6. 本轮实测摘要与边界

执行命令：

```bash
python3 outputs/submission/scripts/selftest.py --work "$PWD/work/test-results"
```

结果：`ok=true`，3 张合成画稿，100 项正向检查通过；保护文本、节点数、边反向、缺 PNG、错样式令牌、错误映射节点数、缺 result 字段七类负例均被拒绝；无 `--allow-synthetic` 时合成记录被真实运行保护拒绝。模型调用次数为 0，故这些结果仅证明确定性辅助链有效，不证明模型生图效果。

同一自测末尾已实际执行 `package_qa.py`：`ok=true`，33 个文件、105510 字节；UTF-8、允许文本类型、单文件/总量上限、符号链接、二进制、凭证样式串、必需文档、frontmatter、Python/JSON/SVG 语法和指定 GitHub URL 均通过。报告为 `work/test-results/package-qa.json`。公开数据不可得和真实模型未运行是首次基线的明确限制；指定 GitHub tag 是否已公开部署未验证，不声称链接现已可访问。
