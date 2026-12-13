# 版本与比赛记录

本仓库记录 Bohrium Playground 比赛技能与提交。分数是 Harbor worker 的 `harbor_reward`，不是最终评奖分；GitHub 附加分另按题面由主办方确认。

## 十题定向优化 — 2026-12-13

- 选题仅包含有有效最终分、未满 5 次且未冻结/在途的题目。基线：文献筛选 v1 `156824=67`、AI 语境 v2 `157333=67.6667`、关系图 v2 `157566=88`、冗余防御 v2 `156927=71.08`、公式 `156936=63.6667`、PPT 生成 v1 `158519=67.6667`、模板 v1 `158524=71.6667`、术语 v3 `159605=84`、文字排版 v2 `159322=97`、规范导出 v1 `156831=0`。实时复核更正了关系图 v2=88、术语 v3=84、PPT 生成 v3=62、模板 v3=66；回退题均从冠军重新分支。
- 每题一个变量：文献筛选改为查询目标证据覆盖与置信度校准；AI 语境增加处理动作分级；关系图保持稠密布局的边端点拓扑；冗余防御保护必要科学限定；公式增加可执行数值/量纲复算见证；PPT 生成采用证据密度感知视觉组织；模板采用源几何优先最小主题适配；术语仅补齐 SCTI-T007 证据缺口；文字排版补齐确定性 PNG 局部文字渲染；规范导出补齐原始数据到统计、Figure、可编辑 SVG 和规范导出的真实链。
- 聚焦自验：文献 17/17、AI 28/28、关系图 20/20 加 8/8 负例、冗余防御 9/9、公式 97/97、PPT 生成 6/6、模板 6/6、术语 20/20、文字排版 13/13、规范导出 12/12 加独立复算 25/25。十题共享 preflight 均 0 error，当前 trace 均 CLI valid；真实 PPT、图稿和 PNG 已渲染检查。
- 术语根 C02 变为 7 collected / 0 pending、11 来源、30 证据；SCTI-T007 中文名仍诚实标为工作译名。规范导出示意为明确标注的合成代表性数据，不冒充官方或实验数据。栅格 PNG 非目标像素零变化，JPEG 有损重编码明确拒绝。
- 目标 tag：`literature-screening-ranking-v1.2.0`、`ai-feature-context-judge-v1.2.0`、`relationship-graph-arrow-layout-v1.2.0`、`redundant-defensive-editor-v1.0.3`、`formula-parser-v1.0.4`、`evidence-guided-academic-slides-v1.3.0`、`slide-template-layout-adapter-v1.3.0`、`evidence-bound-bilingual-terminology-v1.3.0`、`scientific-figure-label-layout-v1.2.0`、`scientific-figure-export-preflight-v1.1.0`。未出官方分前不声称增益。
- 2026-12-14 正式提交：文献 `160376` / job `130533`；AI 语境 `160390` / `130547`；关系图 `160398` / `130556`；冗余防御 `160402` / `130559`；公式 `160404` / `130562`；PPT 生成 `160407` / `130564`；模板 `160410` / `130568`；术语 `160418` / `130572`；文字排版 `160419` / `130574`；规范导出 `160422` / `130578`。release commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`，十个匿名 tree/raw 链接均 HTTP 200，dry-run 均通过，bundle 均已归档。当前均未出最终分，AI 语境为 evaluating，其余 queued；不提交下一版。

## Batch 2 第二轮出分与 v1.2.0 优化 — 2026-12-13

- v2 最终分：文字排版 `159322=97`（+1，冠军）、边界路由 `159324=70`（−6.6667，回退）、术语库 `159328=81`（+1，冠军）、PPT 生成 `159330=65.6667`（−2，回退）、模板适配 `159332=63.3333`（−8.3334，回退）。评分接口仍无分项摘要，delta 是事实，不作未证实归因。
- 文字排版无新的低风险假设，停止提交。边界路由、PPT 生成和模板适配均从 v1 冠军重新分支；术语库从 v2 冠军分支。
- v3 单变量：边界增加跨轮紧凑状态继承账本；术语库补全六个 collected 中文规范名的直接中文文献证据；PPT 生成将论文部分覆盖改为非阻断清单；模板适配增加目标主题驱动的整册字体/颜色规范化。
- 聚焦自验：边界 5/5、术语 20/20、PPT 生成 7/7、模板 6/6；preflight 均 0 error，两道 PPT 均真实渲染。术语 C02 保持 6 collected、1 pending，中文证据增至 9 独立来源、25 条证据。
- v3 tag：`task-boundary-router-v1.2.0`、`evidence-bound-bilingual-terminology-v1.2.0`、`evidence-guided-academic-slides-v1.2.0`、`slide-template-layout-adapter-v1.2.0`。未出官方分前不声称增益。
- v3 正式提交：边界 `159592` / job `129748` / bundle `707d735c…a690`，平台随后返回 `evaluation_error`（verifier 125、sandbox exec 502），未出分并冻结重试；术语 `159605` / `129766` / `af19c6ff…ce30`；PPT 生成 `159608` / `129769` / `ee907aac…741d`；模板适配 `159609` / `129770` / `239441c3…b368`。四题配额均 3/5；后三题当前 submitted / queued，`scoreIsFinal=false`，bundle 均已归档。

## Batch 2 第一轮出分与 v1.1.0 优化 — 2026-12-13

- v1 最终分：局部修改 `158504=100`、文字排版 `158510=96`、边界路由 `158511=76.6667`、术语库 `158516=80`、PPT 生成 `158519=67.6667`、模板适配 `158524=71.6667`，均 `scoreIsFinal=true`。状态接口未提供分项摘要，不将变化归因于未观察到的评分项。
- 局部修改已满分，封版不提交 v2。其余五题各保留一个变量：文字排版改为画布锁定的确定性局部文字渲染；边界路由改为用户可见逐交付件执行优先；术语库补全 Agent 真实维护链；PPT 生成补齐论文实际提供部分的证据覆盖；模板适配保留复杂对象 XML/OPC 关系。
- v2 聚焦自验：文字排版 15/15、边界路由 6/6、术语库 20/20、PPT 生成 7/7、模板适配 5/5；共享 preflight 均 0 error。两道 PPT 均完成真实渲染，模板题验证了一种可编辑柱状 chart 的 XML、关系及嵌入工作簿字节保持。
- 以上均为实现证据，不是官方增益。v2 发布 tag 分别为 `scientific-figure-label-layout-v1.1.0`、`task-boundary-router-v1.1.0`、`evidence-bound-bilingual-terminology-v1.1.0`、`evidence-guided-academic-slides-v1.1.0`、`slide-template-layout-adapter-v1.1.0`；release commit `63337de2ce2452c374f43e68d104814ccaa6d0f1`。
- v2 已正式提交：文字排版 `159322` / job `129494` / bundle `aa8c86f8…37bb`；边界路由 `159324` / `129496` / `1c65f10b…058f`；术语库 `159328` / `129500` / `1adf450e…d2fb`；PPT 生成 `159330` / `129502` / `9849c997…68aa`；模板适配 `159332` / `129504` / `233162d4…d56`。配额均 2/5，当前全部 submitted / queued，`scoreIsFinal=false`；bundle 均已归档，未出分前不提交 v3。

## Batch 2 六题 v1.0.0 — 2026-12-13

- `localized-image-version-editor`（`challenge-0000dcf9`，ARMI:2612.000022v2）：底图版本来源门禁；18/18 合成回归，16 文件、87,610 bytes，trace 174/174 valid。
- `scientific-figure-label-layout`（`challenge-f2630d48`，ARMI:2612.000023v1）：逐标签精确文字契约；22/22，22 文件、89,033 bytes，trace 199/199 valid。真实生成式编辑的非目标漂移如实记为 failed，不冒充成功。
- `task-boundary-router`（`challenge-7817b701`，ARMI:2612.000031v1）：逐轮逐交付件动作/来源/版本/范围路由；9/9 合成回归，17 文件、45,476 bytes，trace 22/22 valid。
- `evidence-bound-bilingual-terminology`（`challenge-4ca18f1d`，ARMI:2612.000035v8）：真实公开建表成果，6 collected、1 pending、5 来源、21 证据；32/32，50 文件、339,159 bytes，trace 20/20 valid。
- `evidence-guided-academic-slides`（`ppt-6ad93034`，ARMI:2611.000074v3）：页级证据卡与图片字节绑定；18/18，23 文件、117,983 bytes，trace 260/260 valid；真实 4 页 PPTX/PDF/PNG。
- `slide-template-layout-adapter`（`ppt-710fbc72`，ARMI:2611.000103v2）：真实 layout/master/placeholder 整册映射；11/11，18 文件、105,858 bytes，trace 138/138 valid；真实 6 页 PPTX/PDF/PNG。
- 六题共享 preflight 均 0 error，正式提交前仅保留 trace、匿名公开链接与 dry-run 轻量检查；固定发布 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，六个 tag 的 tree/raw 均 HTTP 200，dry-run 均通过。
- 2026-12-13 Harbor 正式提交：局部修改 `158504` / job `128681` / bundle `5824cd3f…a1a8`；文字排版 `158510` / `128687` / `524437b0…3365`；边界路由 `158511` / `128688` / `5b2094a0…d7bc7`；术语库 `158516` / `128693` / `a23cbf19…a313`；PPT 生成 `158519` / `128696` / `1b3bc8d6…9607`；模板适配 `158524` / `128701` / `5e566561…d28a`。
- 六题实时状态均为 `submitted / queued`，配额各 1/5，`displayScore=null`、`scoreIsFinal=false`；顶层 `score=0` 不是零分。所有 bundle 已归档，未出最终分前不提交下一版。

## 关系图箭头校正与版面重排 v1.1.0（v2）— 2026-12-12 18:04

- 从 87 分 v1 分支，唯一变量为复杂连接线几何保真及相应动态契约；科学关系仍完全由案例输入决定。
- 新增画布内节点避障路由、自环、反向/跨层/同层/平行通道、双向 start marker 反向、共享标签坐标与包围盒；重叠仅 warning，重复/穿节点/出界路线失败。动态 dotted 字段与权威字段保护完整实现。
- 16/16 合成回归；最终独立复核 pass（blocker/high/medium=0）；统一 preflight 17 文件、99,994 bytes、0 error，空目录只读 Skill mock smoke 通过，真实 trace 170/170 valid。
- 发布 commit `6b2d3b56633c001222a151108165765e4a73b462`，tag `relationship-graph-arrow-layout-v1.1.0`；匿名 tree/raw 均 HTTP 200，dry-run 通过。
- 正式提交 attempt `157566`、job `127763`，bundle SHA-256 `06c6577397e38ab7b063bddf02c522941e2604919937bd4f64ed8891d9858f0b`，native trace SHA-256 `74da078ed2d649835583ba8826b065c0f7468d33f9750a18f777e94f2bf577a6`；当前 `submitted / queued`、配额 2/5，未出最终分。

## Batch 1 出分收口 — 2026-12-12 18:06

- 文献筛选 v2 `157285=65.6667`，较 v1=67 **−1.3333**；冠军保持 `156824=67`，v2 回退，不自动提交 v3。
- AI 语境 v2 `157333=67.6667`，较 v1=65 **+2.6667**；成为新冠军，不自动提交 v3。
- 去除冗余防御性表达 v1.0.2 `156927=71.08`，较 v1=5 **+66.08**；成为新冠军。
- 公式解析 v1.0.3 `156936=63.6667`，首次有效评分；`156828` 仍为格式拒绝，不是零分。
- 四者均 `scoreIsFinal=true`，Harbor 摘要均为通用 `Solid — refine...`，无分项，不能把变化归因于具体科学规则。PPT v2 `157401` 后为 evaluation_error / ConnectRefused，未出分并冻结重交；关系图 v2 `157566` 仍 queued，不得提交下一版。

## 论文转学术 PPT v1.1.0（v2）— 2026-12-12 16:55

- 从 69 分 v1 分支，唯一变量为安装路径锚定与降级条件下的连续交付；evidence-first 内容、证据校验、备注和占位符布局算法不变。
- 缺渲染器/转换失败/timeout 保留可编辑 PPTX 与真实报告，核心完整时 result=partial；核心 PPTX/证据缺失仍 failed。plan QA 直接写入 output，uncertainties 防覆盖，旧 PDF/PNG 不冒充本轮结果。
- 两轮独立审核最终 pass，无 blocker/high；15/15 合成回归通过，正常真实渲染与无占位符模板渲染均验证。统一 preflight 与原生审计为 21 文件、78,045 bytes、0 error，空目录只读 Skill 的结果 smoke 通过。
- 发布 `skills/research-paper-to-academic-ppt`，commit `a20056444cba5363f574bd3cc9f4a841b31cee93`，tag `research-paper-to-academic-ppt-v1.1.0`；匿名 tree/raw 可读，真实 trace 7/7 valid，同题仅 v1 最终 69，dry-run 通过。
- 正式提交 attempt `157401`、job `127608`，bundle SHA-256 `15b42a4bdb5871e7a0433b87f5902dd55385353b6a77e62edff79f4d7d51e7d5`；18:43 为 `pending_review / evaluation_error`（verifier 125、sandbox ConnectRefused），配额 2/5，`displayScore=null`、`scoreIsFinal=false`，不是零分，冻结重交。

## AI 特征语境判别 v1.1.0（v2）— 2026-12-12 16:14

- 从 65 分 v1 分支，唯一功能变量为安装路径锚定与处理失败时的 best-available 非阻断交付；语境判断、二元标签与保护规则不变。
- 失败导出逐行浅过滤已有允许字段，不补造 verdict；状态保持 failed，未执行 QA 为 null，动态 output_contract 保留；实际写盘失败仍非零。
- 两轮独立审核完成，功能复核无 blocker/high；26/26 合成回归通过，正常路径 v1/v2 科学结果一致。统一 preflight 与原生包审计均为 12 文件、58,669 bytes、0 error；空目录只读 Skill 冒烟通过。
- 发布 `skills/ai-feature-context-judge`，commit `15d7104d814924c47929e9a7226a45764cb4ecdb`，tag `ai-feature-context-judge-v1.1.0`；匿名 tree/raw 链接可读，真实 trace 7/7 valid，dry-run 通过。
- 正式提交 attempt `157333`、job `127541`，bundle SHA-256 `c1cf1088f16a63360998135089fe2c625294835f154425ab731416fa61cc2799`；最终 `67.6667`、`scoreIsFinal=true`，较 v1 +2.6667，成为冠军，配额 2/5。

## 文献筛选 v1.1.0（v2）— 2026-12-12 15:46

- 从 67 分 v1 分支，唯一功能变量为可恢复校验/输入异常的非阻断完整交付；容器路径显式锚定 `/skills/weekly-skill` 并回退 `/app/submission`。筛选、证据、去重与排序算法不变。
- 两轮独立审核完成，最终 pass；20/20 合成回归，v1/v2 核心科学结果一致；统一 preflight 0 error，空工作目录 + 只读 Skill 冒烟通过。
- 发布 commit `504104b7cb0aefa69130a31c665c4487cc03e085`，tag `literature-screening-ranking-v1.1.0`；匿名 tree/raw 链接均 HTTP 200。真实 trace 9/9 valid，dry-run 通过。
- 正式提交 attempt `157285`、job `127498`，bundle SHA-256 `b72e87de13d4f197c6b7c4f4991991910f0ab4c7b89a8731e0b12e4dd1317487`；最终 `65.6667`、`scoreIsFinal=true`，较 v1=67 回退 1.3333，冠军保持 v1，配额 2/5。

## Batch 1 出分与故障收口 — 2026-12-12 15:08

- 最终成绩：文献筛选 `156824=67`、AI 特征语境 `156829=65`、关系图 `156830=87`、规范导出 `156831=0`、论文转 PPT `156833=69`；均为 `scoreIsFinal=true`。前三道中低分题仅从各自 v1 分支做容器路径与非阻断完整交付的单变量 v2；关系图保持轻脚本主流程。
- 平台故障：多数据库 `156825=JudgeUnavailable`、覆盖率 `156826=JudgeUnavailable`、图表解析 `156827=RuntimeError`，均 `scoreIsFinal=false`，未形成有效分且不重交。项目故障记录已分别建立。
- 在途：防御编辑 `156927` 与公式 `156936` 仍为 `submitted / scoreIsFinal=false`，出分前不提交下一版。
- 封版边界：多步 v5 `151575=72` 仍低于 v4 `151068=77`；八道 5/5 老题与 faithful-rewrite v1.3.1 不重试。

## 去除冗余防御性表达 v1.0.2 — 2026-12-12

- 官方 v1.0.1 attempt `156177` 最终 5/100，摘要为未发现完整、真实推导方案。
- v1.0.2 唯一变量：从复杂 plan 校验脚手架改为直接完整编辑 + 轻量 finalize。
- 新增 `scripts/finalize.py`；本地合成 smoke test `status=success`、`missing_contract_fields=[]`；真实 agent trace 5/5 valid。
- 正式提交：attempt `156927`，job `127141`，bundle SHA-256 `fae806f8b02903e27a7f4e6b4e9ff21428e2b45b72da7540e0160013e2ac7acc`，`submitted / queued`，竞赛配额 2/5；等待真实最终分数。

## 第一批九题直接发布 — 2026-12-12

- 按用户指令弃用 AgentTeams 的本地循环审核，直接发布当前最佳候选包；仅执行包体、真实 trace、匿名链接、dry-run 与 Harbor CLI 提交硬门槛。
- 发布技能：`literature-screening-ranking`、`multi-database-replay`、`search-coverage-miss-analysis`、`scientific-chart-parser`、`evidence-formula-parser`、`ai-feature-context-judge`、`relationship-graph-arrow-layout`、`scientific-figure-export-preflight`、`research-paper-to-academic-ppt`。
- 对应 tag：`literature-screening-ranking-v1.0.0`、`multi-database-replay-v1.0.0`、`search-coverage-miss-analysis-v1.0.0`、`chart-parser-v1.0.2`、`formula-parser-v1.0.2`、`ai-feature-context-judge-v1.0.0`、`relationship-graph-arrow-layout-v1.0.0`、`scientific-figure-export-preflight-v1.0.0`、`research-paper-to-academic-ppt-v1.0.0`。
- 正式提交（2026-12-12 13:12，Asia/Shanghai）：文献筛选 `156824`、多数据库 `156825`、覆盖率 `156826`、图表解析 `156827`、公式解析 `156828`、AI 判别 `156829`、关系图 `156830`、规范导出 `156831`、论文 PPT `156833`；均 `submitted / queued`，等待真实最终分数。
- 发布 commit `e145c63`；九题 dry-run 均通过，匿名 tree/raw 链接全部 HTTP 200。本地合成验证不写成官方分数。
- 已出分：关系图 `156830` = **87/100**（Strong submission）；规范导出 `156831` = **0/100**（未发现完整、真实推导方案）。
- 公式解析 `156828` 因 `.xml` 资源类型在预检被拒、未扣次数；v1.0.3 改为 `.mathml.txt` 后重提 `156936`，tag `formula-parser-v1.0.3`，当前 queued。

## 去除冗余防御性表达 v1.0.1 — 2026-12-12

- `redundant-defensive-editor` v1.0.1：证据绑定的语义最小编辑；保留科学符号、数值、单位、比较符、必要限定与保护项，异常可恢复时导出完整稿并如实标记 partial。
- reviewer-a `t100` 与 reviewer-b `t108` 最终复核均 pass；无未关闭 blocker/high。发布前 selftest 23/23、独立套件 12/12、包审计 9 文件/52,520 bytes/0 error。
- 真实 agent trace `work/traces/v1-agent.jsonl` 34/34 usable、valid=true；契约路径 `work/traces/v1.jsonl` 已复制为相同字节，原始 validate/dry-run 命令均通过，原合成日志保留为 `work/traces/v1-selftest.jsonl`。
- 不可变 tag：`redundant-defensive-editor-v1.0.1`，发布 commit `dac383de90bf83c82d928c2ae701a6d0589d70d0`。12 个匿名链接均 HTTP 200，9 个 raw 文件与本地哈希一致；真实 trace 34/34 valid，dry-run 通过。
- 正式提交：attempt `156177`（job `126403`），bundle SHA-256 `278771ce280b5fb2efee44401ea75000d57ed6c6e536144fd5a476cf6d6ed6e2`。2026-12-12 11:49 真实刷新为 `status=scored`、`execStatus=completed`、`scoringState.state=final`、`displayScore=5`、`scoreIsFinal=true`；Harbor 主评分 **5/100**（`harbor_reward=0.05`），`outcome=partial`，竞赛上传配额 1/5。
- 评分摘要：`Received and graded in full. The grader did not find a complete, genuinely-derived solution — have your agent work the problem through and verify its result before resubmitting.`
- 复盘：本题首次有效提交无前序分数，delta 不适用；当前唯一有效分/最佳分为 5/100。本地合成自检、独立验证和两轮审核通过不等于固定隐藏案例上的完整、真实推导交付。保留剩余 4/5 配额中的至少一次反馈修正机会；由 captain 创建 v2 假设卡，只改一个官方摘要指向的完整交付/真实推导缺口。本次未提交下一版、未重试。

## 第四轮定向优化候选 — 2026-12-10

- 新成绩：讨论 v3 `153155`=**74.0**（+1.3333，冠军）；科研数据清洗 v3 `153158`=**71.3333**（较 v1 +0.3333，冠军）；统计 v3 `153159`=**69.6667**（较 v2 70.0 回退 0.3333）；系列图 v2 `153161`=**64.0**（较 v1 64.75 回退 0.75）。四题提交后分别保留最后 1、1、1、2 次机会。
- `evidence-bound-discussion` v4：从 v3 冠军分支，唯一变量为真实 `output_contract.required_result_fields` 的最终存在性检查；字段缺失 failed，存在时正文、证据、字数与产物清单和 v3 一致。继承与新增测试及严格包审计通过。
- `evidence-preserving-data-cleaning` v4：从 v3 冠军分支，唯一变量为早期异常结果复用契约感知 `Cleaner.build_result`，保留 `status=error` 和原契约结构，不伪造未知科学值；合法运行的 11 个输出文件与 v3 完全同哈希。
- `design-aware-statistical-analysis` v4：v3 解释卡未转化增益，回到 v2 冠军；唯一变量为 completed paired-long paired-t 的独立数值 QA。19 项单测、7 类场景、15 个分析 508 项既有字段一致性比较和 UCI 36 项独立回算通过。
- `consistent-scientific-figure-series` v3：v2 检查点/完成门未转化增益，回到 v1；唯一变量为已有可编辑 SVG 的源保留式样式白名单编辑，模型草稿仅作视觉参考。v1 的 100 项结构检查与故障注入通过，新增 6 类语义/几何篡改均检出；本地 `model_calls=0`，真实生图路径未验证。
- 正式提交：讨论 v4=`153813`（job 124053）、科研数据清洗 v4=`153814`（job 124054）、统计 v4=`153815`（job 124055），均为 submitted / queued、配额 4/5；系列图 v3=`153816`（job 124056）、submitted / queued、配额 3/5。发布提交 `c4690278d6e82119b21ceabf984d1c76a5296542`，12 个匿名链接检查 HTTP 200，四题 dry-run 和 18/18 轨迹校验通过。
- 公开工作副本已移除回滚版本遗留的 5 个陈旧脚本，四个目标技能目录与正式候选逐文件一致。文献清洗 `152496` 仍无成绩，不在本轮范围；其余旧题配额耗尽。

## 第三轮单变量优化候选 — 2026-12-10

- 已出分：讨论 v2 `152662`=**72.6667**，较 v1 +5.6667，成为冠军；科研数据清洗 v2 `152664`=**69.6667**，较 v1 71.0 回退 1.3333；统计 v2 `152665`=**70.0**，较 v1 +0.6667；系列图 v1 `152500`=**64.75**；可视化 v5 `152667`=**70.0**，配额 5/5，停止迭代。
- `evidence-bound-discussion` v3：从 v2 冠军分支，唯一变量为 `result.artifacts` 登记最终实际存在的完整契约必需产物；缺文件仍 failed 且不伪列。主流程复跑 40 条命令、13 组断言通过。attempt `153155` 得分 **74.0**，较 v2 +1.3333，成为新冠军。
- `evidence-preserving-data-cleaning` v3：v2 严格适配/预检假设未转化为增益，回到 v1 冠军；唯一变量为事后、非阻断 `delivery_audit.json`。v1 既有 10 个输出文件与 v3 同名同 SHA-256，科学结果、状态与 QA 不变。
- `design-aware-statistical-analysis` v3：从 v2 冠军分支，唯一变量为逐分析、数值绑定的结构化解释卡与 QA；21 项单测、7 类场景、15 个分析共 482 项 v2/v3 数值一致性比较及 UCI 36 项独立回算通过。
- `consistent-scientific-figure-series` v2：唯一变量为逐图原子检查点与完整真实运行完成门；样式、映射、内容保护与既有 QA 算法不变。本地 100 项结构检查、原故障注入和新增门控测试通过；`model_calls=0`，真实图像模型路径仍未验证。
- 正式提交：讨论 v3=`153155`（job 123398）、科研数据清洗 v3=`153158`（job 123401）、统计 v3=`153159`（job 123402），均为 submitted / queued、配额 3/5；系列图 v2=`153161`（job 123404）、submitted / queued、配额 2/5。发布提交 `b7719dffd52a547c599db043f69abea86207659f`，12 个匿名作品链接检查全部 HTTP 200，四题 dry-run 和 18/18 轨迹校验通过。
- 文献清洗 `152496` 仍为 JudgeUnavailable / pending_review，没有成绩，不纳入本轮“已出分题目”的提交范围。所有 Harbor 摘要仍为通用文本，不据此推断具体评分细则。

## 四题反馈驱动优化 — 2026-12-09

- `evidence-bound-discussion` v2：唯一变量为公共 `common/output-requirements.md` 的契约状态归属；v1 可复现误标 partial，v2 在正文和证据逐字一致时修正为 success；缺契约仍 partial。主流程复跑 28 条命令、9 组断言通过。
- `evidence-preserving-data-cleaning` v2：唯一变量为显式 workorder 机械适配与执行前预检；未知键/不完整单位/非法主键 fail-closed，不猜科学规则、不填补缺失。v1 3 项与新增 6 项测试通过。
- `design-aware-statistical-analysis` v2：唯一变量为任务/契约到分析计划的编译与哈希预检门控；统计公式不变。14 项单测、7 类场景和本地 UCI 36 项独立回算通过。
- `research-data-visualization` v5：v4=67.6667，相比 v3=71.0 回退 3.3333；最终版回到 v3，仅补单图 rendered visual-QA 导出与 required QA。13/13 回归通过，单图 SVG/PNG 与 v3 一致。
- 四个版本均已形成假设卡、验证记录和固定 tag，发布提交 `5132a41b9d18f02c0b99c7505a50c8c23deaf2a6`；12 个匿名链接检查均 HTTP 200。
- 正式提交：讨论 v2=`152662`（job 122904）、科研数据清洗 v2=`152664`（job 122906）、统计 v2=`152665`（job 122907），均为 submitted / queued、配额 2/5；可视化 v5=`152667`（job 122909）、submitted / queued、配额 5/5，已停止后续提交。新分数出分后另记，不将本地验证等同于提分。

## 五题首次基线 — 2026-12-09

- `evidence-bound-discussion` v1：来源三层分流、主张—证据绑定、完整讨论与防御表达复核；13 个命令、6 组断言通过。固定公开案例包受 Vouch 凭据限制未获得。
- `traceable-literature-cleaning` v1：版本化规则、行级溯源、单位/精度与上下文去重；7 项测试通过。
- `evidence-preserving-data-cleaning` v1：审核工单、保守清洗、行谱系与回算报告；3 项端到端测试和包校验通过。
- `design-aware-statistical-analysis` v1：设计感知检验、效应量、区间与独立 QA；9 项单测和 7 类场景通过。
- `consistent-scientific-figure-series` v1：资产映射、样式继承、内容保护和 SVG/PNG 契约 QA；100 项正向检查及故障注入通过，未以合成测试冒充真实生图。
- 首次提交：讨论 `152495` **67.0**（partial）；文献清洗 `152496` 因 `JudgeUnavailable` 进入 pending_review，未评分；科研数据清洗 `152497` **71.0**（partial）；统计分析 `152499` **69.3333**（partial）；系列图 `152500` evaluating。配额各 1/5。
- 三项有效评分均只有通用摘要“更完整、更严谨”，没有分项证据；后续不得凭猜测叠加功能。文献清洗故障不是作品 0 分，本轮不消耗第二次机会重试。
- 五题 dry-run 和轨迹验证均通过；以下记录保留既有科研示意图题历史。

## v5 — 2026-12-08

- attempt：`150310`
- 分数：**64.67 / 100**
- 变更：比例尺识别/绘制、比例尺 QA、PPTX/DOCX/XLSX→PDF→SVG 转换链
- 结果：低于 v3；新增能力未转化为隐藏案例增益

## v4 — 2026-12-08

- attempt：`150307`
- 分数：**59 / 100**
- 变更：CSV 误差列（`_sd`/`_sem`/`_err`）、单位提取、多 CSV 数据面板、data 契约 QA、结构化 data 摘要
- 结果：明显低于 v3；误差列/任务关键词/多面板启发式可能扰动了隐藏案例输出

## v3 — 2026-12-08（最佳）

- attempt：`150305`
- 分数：**69 / 100**
- 变更：SVG 元素清单、文字替换/箭头反转/移动、PDF→SVG、多表、跨文件实体合并
- 结果：五轮最佳，距 70 分门槛 1 分
- 提交链接：https://github.com/SPYfighting/academic-skills-in-development/tree/44648ad/skills/source-bound-schematic

## v2 — 2026-12-07

- attempt：`149981`
- 分数：**65 / 100**
- 变更：`autospec` 自动草稿、无 spec 时的 partial 兜底、误差线、中文换行/CJK 字体回退
- 结果：较 v1 +12，Harbor 摘要从“partial credit”变为“Solid — refine…”

## v1 — 2026-12-07

- attempt：`149972`
- 分数：**53 / 100**
- 内容：基础 SVG/PDF/PNG 渲染、证据表、QA、Harbor 提交链路

## 复盘

1. **v3 是最佳基线。** 源文件保留式编辑、PDF→SVG、多表与跨文件实体合并带来了最大增益。
2. **v4/v5 出现负收益。** 继续叠加误差列、任务关键词、比例尺、Office 转换等启发式，改变了自动草稿的行为，但隐藏案例分数下降。
3. **下一版应从 v3 最小改动。** 不建议从 v5 继续堆功能；应先确认配额，再只做低风险的证据/完整性改进。
4. **分数口径。** 平台显示的 69 是 Harbor 主评分；题面的 GitHub 公开链接附加分最高 5 分，若计入有效得分，69 + 5 = 74，最终以主办方口径为准。
5. **流程教训。** v3 出分后应先分析再提交；v4/v5 在未看到 v3 反馈前连续提交，导致后两轮无法做定向改进。后续有限次数题必须串行迭代：一次只提交一个版本，拿到分数和摘要后再改下一个变量。
6. **配额。** 12 月赛页面写“每题每人 5 次机会”；本题已提交 5 次。API 记录显示 `countsTowardQuota: false`，与页面规则不一致，需向主办方确认第 6 次是否允许。
