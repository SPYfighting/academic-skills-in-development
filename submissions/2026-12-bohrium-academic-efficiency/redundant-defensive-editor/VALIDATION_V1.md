# v1.0.1 发布验证

- 对象：`outputs/v1/submission/` 与权威仓库 `skills/redundant-defensive-editor/`。
- 审核：reviewer-a `t100` pass；reviewer-b `t108` pass。
- 包体：9 个 UTF-8 文本文件，52,520 bytes，最大单文件 33,309 bytes；无 AppleDouble、`__pycache__`、pyc、符号链接、凭据或个人绝对路径。
- 包汇总 SHA-256：`68d332aa976fc84033d4efb7b3ebe257ae83013323eef7b8138a66e930170d6d`。
- 发布前新鲜验证：selftest 23/23；独立套件 12/12；包审计 0 error。
- 真实 trace：`work/traces/v1-agent.jsonl`，34/34 usable，`valid=true`。
- 真实 trace：`work/traces/v1-agent.jsonl`，34/34 usable，valid=true。契约路径 `work/traces/v1.jsonl` 已复制为相同字节并复跑原始 validate/dry-run，均退出码 0；原合成日志保留为 `work/traces/v1-selftest.jsonl`。历史审核文档保留审核时状态，当前以 `work/release-trace-path-amendment.md` 为准。

匿名 HTTP 200、dry-run 与正式提交结果如下。

## 发布与提交结果

- 发布 commit：`dac383de90bf83c82d928c2ae701a6d0589d70d0`；带注释 tag object `d015df7f93cf23ec86373f3af5736ad4f65d059b` 指向同一 commit。
- 匿名验证：仓库、tag 技能目录、SKILL 页面与 9 个 raw 文件均 HTTP 200；9 个 raw 文件 SHA-256 与本地一致。证据：题目工作区 `work/release-anonymous-http.json`。
- 真实 trace 发布前复核：34/34 usable，valid=true。
- dry-run：`status=dry_run`，bundle SHA-256 `91b1827ddfde545d346d0ef40960969860976f9f116c6c77ea955ac72ab9cf28`，152,666 bytes。
- 契约路径复跑：`work/traces/v1.jsonl` 与真实 agent trace 字节一致；原始 dry-run 返回 `status=dry_run`，bundle SHA-256 `2d45fd5bb38a56eb7df4ca98beeb8a2dd59f6a64c36506e05dd2cd075d0f0efa`，152,654 bytes。未重新提交。
- 正式提交：attempt `156177`，job `126403`，bundle SHA-256 `278771ce280b5fb2efee44401ea75000d57ed6c6e536144fd5a476cf6d6ed6e2`，152,666 bytes，31 entries；native trace SHA-256 `ba711e7b7faccfddf1277ebba71611060979ef66d999ef8ca9b8558b71853dfd`。
- 回执：提交时 `submitted / queued`；2026-12-12 05:19 刷新为 `submitted / evaluating`、`workerStatus=evaluating`。`displayScore=null`、`scoreIsFinal=false`，竞赛上传配额 1/5。未等待出分，不准备下一版。
