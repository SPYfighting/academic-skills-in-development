# 提交记录

当前状态：v3 / v1.0.3 attempt `160402`、job `130559` 已正式提交；`status=submitted`、`scoringState=queued`、`displayScore=null`、`scoreIsFinal=false`，保守配额 **3/5**。回滚冠军仍为 v2 attempt `156927`（最终 **71.08/100**）；未出最终分前不提交下一版。以下保留历史记录。

## 调研状态

- 2026-12-12：requirements `t6` 已 pass，36/36 核验通过；选定“证据绑定的语义最小编辑”v1 基线，尚未实现、未 dry-run、未提交。
- 固定案例数据集因无 Vouch 会话未获得，API 未列 `interface-example`；实现与评审须保留该边界，运行时发现真实契约。

| 时间（UTC） | attempt id | 分数 | 状态 | 版本 |
|---|---|---:|---|---|
| 2026-12-11T21:16:54Z | 156177 | **5** | scored / final | v1.0.1 / dac383d |
| — | — | — | 无提交 | requirements 调研阶段 |

## v1 本地候选（非 attempt）

- 日期：2026-12-12；目录 `outputs/v1/submission/`，Skill `redundant-defensive-editor` v1.0.1。
- 唯一变量：是否加载 v1 Skill；内部仅实现证据绑定的语义最小编辑流程。
- t107 修复后本地合成自检 23/23、独立套件 12/12 通过；包体审计 9 个 UTF-8 文本文件、52,520 bytes、0 error。
- 本地合成自检日志：`work/traces/v1-selftest.jsonl`；本轮真实 agent trace：`work/traces/v1-agent.jsonl`。契约路径 `work/traces/v1.jsonl` 已复制为真实 agent trace 的原字节副本（SHA-256 `ba711e7b…53dfd`），34/34 usable、`valid=true`。正式提交使用相同字节；路径修订见 `work/release-trace-path-amendment.md`。
- 详细记录：`work/v1-验证记录.md`。本地结果不代表官方评分。
- 2026-12-12：独立验证 `t26` 首次因 `TRANSPORT` 连接错误中断，未形成结论；attempt 2 重试后完成验证并 **失败**。
- 独立套件 12 项中 6 项失败，发现 2 blocker、3 high、1 medium：无效证据行号、保护项来源伪造、`output_contract` 字段丢失、未绑定原稿仍 success、损坏 DOCX traceback、render 缺正文输出空白。
- 修复 `t73` 已完成：定位符/保护来源/动态契约/原稿绑定/DOCX 异常/render 缺正文六项均已实现；指定 Verify 17/17、临时验收 10/10。旧独立套件 11/12，唯一失败是旧正例仍要求 success，与“缺失 review_status 必须 partial”的新规则冲突。
- 重验 `t74` **通过**：指定 selftest 17/17、count_pkg 9 文件/46,329 bytes/最大 28,636/AppleDouble 0、独立套件 12/12，submission 前后哈希一致。旧 test_01 已按正确契约调整，未改实现。
- 当前门禁：attempt `156177` 已真实出最终分 5（`displayScore=5`、`scoreIsFinal=true`）；后续保留至少一次基于官方反馈的修正机会，v2 由 captain 在复盘后创建，本任务不准备或提交下一版。
- 2026-12-12：第一轮审核 `t36` **needs_revision**（1 blocker / 2 high / 2 medium）：保护项来源弱匹配可接受虚构文本、当前 trace 为 selftest 日志导致 usable_events=0、GITHUB_URL 未定位 skills 子目录、requirements 哈希未闭合、版本文档仍为 v1.0.0/33,374 bytes。
- 已派生修复 `t85`（writing-builder）→ 复核 `t86`（reviewer-a）；`t46` 已改为依赖 `t86`。tag 创建与匿名验证保留为 integration 门禁，修复与复核通过前暂停提交。
- t85 已 `completed`：严格保护项来源包含关系与虚构反例、role/content 真实 agent trace（当时 valid=true）、计划 tag 下 skills 子目录 URL、post-t6 六文件哈希修订、v1.0.1/45,557 bytes 文档同步。指定自检 18/18、独立套件 12/12、六文件绑定 all_match=true；未提交、未 dry-run、未打 tag、未 push。changedPaths 兼容空数组，实际清单见 task output 与 `work/t85-修复验证.md`。
- 复核 `t86` **needs_revision**：RA-01/03/04 已关闭，新鲜自检 18/18、独立 12/12、包 9 文件/45,557 bytes、当时 trace valid=true、六文件哈希全匹配。剩余 2 medium：假设卡第 8/73 行仍写 v1.0.0；agent trace 第 14 行仍记录旧包体 45,485 bytes，未绑定最终字节。
- 已派生修复 `t99`（writing-builder）→ 复核 `t100`（reviewer-a）；`t46` 已改为依赖 `t100`。修复与复核通过前暂停提交。
- t107 已修复科学符号规范化、数值/单位/比较符来源支持、真实 QA、保护项语义等价与 trace 文档；指定自检 23/23、独立 12/12、t46 探针全部符合预期、trace 34/34 valid、六文件 all_match=true；包 9 文件/52,520 bytes/0 error。tag/匿名 HTTP200 仍留 integration；未提交。

## v1.0.1 正式提交（attempt 156177）

- 发布时间：2026-12-12 05:16:54（Asia/Shanghai）；attempt `156177`，Harbor job `126403`。
- 版本/commit：`redundant-defensive-editor` v1.0.1，commit `dac383de90bf83c82d928c2ae701a6d0589d70d0`，不可变 tag `redundant-defensive-editor-v1.0.1`。
- 提交包：9 文件 / 52,520 bytes，包汇总 SHA-256 `68d332aa976fc84033d4efb7b3ebe257ae83013323eef7b8138a66e930170d6d`。
- 正式 bundle：SHA-256 `278771ce280b5fb2efee44401ea75000d57ed6c6e536144fd5a476cf6d6ed6e2`，152,666 bytes，31 entries；native trace SHA-256 `ba711e7b7faccfddf1277ebba71611060979ef66d999ef8ca9b8558b71853dfd`。
- 提交前：最终审核 `t100`/`t108` 均 pass；新鲜 selftest 23/23、独立 12/12、包审计 0 error；真实 trace 34/34 valid；dry-run 通过；12 个匿名链接均 HTTP 200，9 个 raw 文件与本地逐字节哈希一致。
- 回执：提交时 `status=submitted`、`scoringState=queued`；2026-12-12 05:19 只读刷新为 `scoringState=evaluating`、`workerStatus=evaluating`。两者 `displayScore=null`、`scoreIsFinal=false`，竞赛上传配额 `used=1/limit=5`。API attempt 字段 `countsTowardQuota=false` 与竞赛页规则并存，按更保守口径计 1/5。
- 证据：`work/release-submission-record.json`、`work/release-submit.txt`、`work/release-dry-run.txt`、`work/release-trace-validate.txt`、`work/release-anonymous-http.json`、`work/release-trace-path-amendment.md`、`work/release-trace-validate-contract.txt`、`work/release-dry-run-contract.txt`。
- 下一步：v1 已真实出分 5。暂停继续堆本地边界测试，先按官方摘要定位“未形成完整、真实推导方案”的根因；v2 只改一个官方摘要指向的缺口，再按两轮审核与提交硬门槛执行。

## t66 最终刷新与复盘（2026-12-12 11:49，Asia/Shanghai）

- 真实 CLI：`/home/dev/.local/bin/playground status --attempt-id 156177 --json`，退出码 0；原始回执保存为 `work/attempt-156177-final.json`。
- 终态：`status=scored`、`execStatus=completed`、`scoringState.state=final`、`displayScore=5`、`scoreIsFinal=true`。
- 正式分数：Harbor 主评分 **5/100**（`harbor_reward=0.05`、`harbor_score=5`、`playground_score=5`）；`outcome=partial`。顶层 `score=0` 的旧 evaluating 记录未被当作零分。
- Harbor/评分摘要：`Received and graded in full. The grader did not find a complete, genuinely-derived solution — have your agent work the problem through and verify its result before resubmitting.`
- 相对基线 delta：这是本题第一次有效提交，无同题前序分数，delta 不适用；当前最佳/唯一有效分为 5/100。
- 可能原因：官方摘要只指向“未形成完整、真实推导方案”，没有分项证据。本地 23/23、独立 12/12 与审核通过只证明合成契约和实现边界，不能证明三个固定隐藏案例上的完整编辑结果；下一步应优先核查真实案例上的完整交付、原稿绑定、证据链与状态判定，而不是继续增加本地检查密度。
- 下一步：保留剩余 4/5 配额中的至少一次反馈修正机会；由 captain 在查看真实分数后创建 v2 假设卡，只改一个官方摘要指向的缺口。本任务未提交下一版、未重试、未推送仓库。

## v1.0.2 直接正式提交（2026-12-12 14:00，Asia/Shanghai）

- 唯一变量：从复杂 plan 校验脚手架改为直接完整编辑 + 轻量 finalize。
- 发布 commit `670625a`，不可变 tag `redundant-defensive-editor-v1.0.2`；匿名 tree/raw 链接 HTTP 200。
- attempt `156927`，job `127141`；bundle SHA-256 `fae806f8b02903e27a7f4e6b4e9ff21428e2b45b72da7540e0160013e2ac7acc`，44,704 bytes，31 entries。
- native trace SHA-256 `7592ec83e182ad602f8a28d315d2f9e87b6c28e1ed1f8fdcbe14636052911bcd`；5/5 valid；dry-run rc=0。
- 本地合成 smoke test `status=success`、`missing_contract_fields=[]`；不代表官方分数。
- 回执 `submitted / queued`，竞赛配额 2/5；等待真实最终分数，不准备 v3。
- 2026-12-12 18:06 最终刷新：`scored / completed`，`displayScore=71.08`、`scoreIsFinal=true`、`harbor_reward=0.7108`；摘要 `Received and graded in full. Solid — refine for a more complete and rigorous solution.` 较 v1=5 **+66.08**，v1.0.2 成为冠军。通用摘要不能证明具体语义机制；保留剩余 3 次中的反馈修正机会，本阶段不自动提交 v3。

## v3 / v1.0.3 本地候选（非 attempt，2026-12-13）

- 实现起点：从 `outputs/v2/submission/` 完整复制到 `outputs/v3/submission/`；唯一语义变量为必要科学限定保护。`scripts/finalize.py` 与 v2 字节一致。
- 保护范围：因果强度、适用范围、样本/条件、统计不确定性、相关非因果、探索性与已证实边界；保留 v2 有效删除规则、原文事实/数字和授权范围，不新增风格目标。
- 聚焦合成回归 **9/9 通过**：六组完整/差异反例及 finalize、partial/坏输入、v2 完整性均通过；证据 `work/selftest-v3/results.json`、`work/v3-验证记录.md`。
- 共享 preflight-smoke：`ok=true`，0 error / 0 warning，9 个文本文件 / 26,244 bytes，smoke 退出码 0；证据 `work/preflight-v3.json`。
- 当前 trace：Playground CLI **22/22 usable、valid=true**；证据 `work/traces/v3.jsonl`、`work/trace-validation-v3.json`。
- 计划 tag：`redundant-defensive-editor-v1.0.3`。本轮未 Git、未发布、未 dry-run、未提交，无 v3 attempt id；冠军仍为 v2 attempt `156927`，保守配额 **2/5**。

## v1.0.3（v3）正式提交（2026-12-14 00:04:45，Asia/Shanghai）

- attempt `160402`；job `130559`。
- 发布 commit `ba6236a63236ac8dac876b7d8ee639126914c6e6`；tag `redundant-defensive-editor-v1.0.3`。
- bundle SHA-256 `8ad3b917abbbd436ee39334c16f84eb17d83211c3db2415475a5a86d4dcef2d6`。
- 当前状态：`status=submitted`；`scoringState=queued`；`displayScore=null`；`scoreIsFinal=false`，未出分，不记为 0 分。
- 竞赛上传配额：`3/5`。
- 回滚冠军：v2 attempt `156927`，最终 **71.08/100**。
- 原始回执：`work/v3-submit.json`。
- 下一步：未出最终分前不提交下一版；本记录不预测分数。

