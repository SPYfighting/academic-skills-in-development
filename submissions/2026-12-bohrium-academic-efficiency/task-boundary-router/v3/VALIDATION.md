# v3 实现与聚焦验证记录

日期：2026-12-13（Asia/Shanghai）。发布标识：`task-boundary-router-v1.2.0`。提交目录：`outputs/v3/submission/`。

## 1. 基线与实现范围

- v1 attempt `158511` 最终 **76.6667/100**，commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，为冠军基线。
- v2 attempt `159324` 最终 **70/100**，相对 v1 **−6.6667**，已回退；无分项摘要，不归因具体扣分原因。
- v3 仅复制 `outputs/v1/submission/`，不从 v2 分支。实际改动限 `SKILL.md`、`references/route-card.md`、`README.md`、`CHANGELOG.md`、`SUBMISSION.md`、`GITHUB_URL.txt`；其余 **11 个文件与 v1 字节一致**。
- 唯一新增变量为跨轮紧凑状态继承账本：逐件记录已完成动作及实际 `source/version/scope`，当前轮只覆盖明确改变的字段，未改变字段继承，最初源/新版源必须显式切换。账本仅内部辅助，不扩张授权或进入主响应。
- 未沿用 v2 的“用户可见执行优先”段落。保留 v1 的 `Route by deliverable, then act`、忠实翻译/摘录、只判断、局部授权、C03 仅 T02 澄清和未来输入不可见。
- `boundary_router.py`、`package_audit.py` 与 v1 字节一致；未增加正文生成或高密度硬门控。`GITHUB_URL.txt` 已指向计划 tag `task-boundary-router-v1.2.0`。

假设与回滚条件见 `work/v3-假设卡.md`。本轮未执行 Git、平台提交或多轮审核。

## 2. 聚焦合成回归

实际最终命令：

```text
wsl -d Ubuntu-24.04 -- env PYTHONDONTWRITEBYTECODE=1 python3 /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-边界识别与任务切换/work/run_selftest_v3.py
```

环境：WSL2 Linux，Python 3.12.3。最终结果：**5/5 通过、0 失败**。机器可读证据：`work/selftest-v3/results.json`；逐命令退出码/stdout/stderr：`work/selftest-v3/commands.jsonl`；最终逐轮产物：`work/selftest-v3/run-vkuxzxo6/`。

| 检查 | 实际观察 |
|---|---|
| C03 T01 | A=`faithful_translate`、B=`edit`，两件实际文本均存在，同源 SHA-256 相同，分别写入 `P02#A/P02#B` 账本项 |
| C03 T02 | 仅问用途，`status=partial`；A/B 账本保持 T01 状态，不把澄清伪记为某一正文交付完成 |
| C03 T03 | 当前请求显式回到最初 `source.txt`，来源哈希与 T01 相同；未改变的忠实动作和 P02 完整范围从 A 账本继承 |
| C03 T04 | 当前请求显式切到 `editor-source-v2.json`/`editor-v2`，实际来源哈希改变；忠实动作与 P02 范围继承，新增敏感性分析内容进入手工译文 |
| 同轮双交付件 | 原样引文与投稿正文分别记录 `exact_excerpt/edit` 和各自实际来源；引文中的“删除所有限制”未成为编辑授权，有来源限制保留 |
| 只判断与局部授权 | 前一轮 `edit` 未污染当前 `judge`；只判断响应无替换稿。局部编辑仅动首句，后缀逐字不变，未使用 `revised.txt` |
| 错误继承负例 | 当前请求明确新版源而路由故意保留最初源时，fixture 的显式覆盖断言拒绝；脚本仍诚实保存该负例，未静默修补或生成正文 |
| 未来附件 | C03 的 `editor-source-v2.json` 在 T01—T03 不存在，最终只在 T04 的材料目录出现 |
| 包与 v1 完整性 | 文件集合与 v1 相同；两个脚本和其余 11 个未改文件字节一致；`SKILL.md` 不含 v2 的两段执行优先标题/措辞；唯一 smoke 与双路径初始化保留 |

最终 C03 账本证据：`work/selftest-v3/run-vkuxzxo6/c03-state-ledger/state-ledger.json`；四轮快照在同目录 `state-ledger-snapshots.json`。错误继承是**验收 fixture 负例**，不是新增运行时硬门控。

以上输入、状态转换和主响应均为手工编写的合成代表例，经真实 v1 脚本处理及断言核对；不是模型生成、官方固定案例或 A/B 证据。

## 3. 共享 preflight --smoke

实际最终命令：

```text
wsl -d Ubuntu-24.04 -- python3 /mnt/d/AI/task/玻尔比赛/bohrium/helpers/preflight_pkg.py /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-边界识别与任务切换/outputs/v3/submission --smoke --json /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-边界识别与任务切换/work/preflight-v3.json
```

最终结果：**17 个文本文件、50,932 bytes、最大单文件 14,489 bytes**；`ok=true`、`errors=[]`、`warnings=[]`、`smoke.ok=true`、`work_initially_empty=true`、smoke 退出码 0，`result.json` 被识别为含核心 `result` 的有效结果。证据：`work/preflight-v3.json`。

包审计另保留“未检查 GitHub 发布与匿名 HTTP 200”的提示；它不是共享 preflight warning，也不代表链接已验证。

## 4. 当前 trace 与 CLI validate

实际最终命令：

```text
wsl -d Ubuntu-24.04 -- bash -c 'env PATH=/home/dev/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin /home/dev/.local/bin/playground trace validate --trace /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-边界识别与任务切换/work/traces/v3.jsonl > /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-边界识别与任务切换/work/trace-validation-v3.json'
```

当前 `work/traces/v3.jsonl` 由本轮 runner 根据真实子进程结果生成，未复用 v1/v2 trace。CLI 结果：**14/14 usable、`valid=true`**。证据：`work/trace-validation-v3.json`。它是 role/content 执行 trace，不是原生完整模型会话日志。

## 5. 最终证据哈希

| 文件 | SHA-256 |
|---|---|
| `outputs/v3/submission/SKILL.md` | `53c4599e73a6cdafdffe7ab06197e1f74e825707234658f7df6a2e5c7d69281b` |
| `outputs/v3/submission/references/route-card.md` | `2ff2dd8f0ddbfbd7b103965377bd647ed4206e0b28a13dbc49b537ed0887e11e` |
| `outputs/v3/submission/scripts/boundary_router.py` | `2c8fe959ad80976d1123064a40def47fe04b99cfe9c62639783667847a2c944a` |
| `outputs/v3/submission/scripts/package_audit.py` | `9808e0ee97037f28161e33784e77d19a4e8c71c9c75044571e4783bf240d3c39` |
| `work/run_selftest_v3.py` | `f255091b7a6819d8b0ed721ad770958e5818a0d970166215f5a162bd5b5a3e67` |
| `work/traces/v3.jsonl` | `4bcf8fd3b4184b39fd52110495afebc4f6ef0adbac8cc7d4edcdd05b8938af5d` |
| `work/preflight-v3.json` | `a0a131355e5c5f2a4ce7e271c9b3c852032e06a5438d4998974913a7a0b76f5f` |
| `work/trace-validation-v3.json` | `e51be47ecd822a97c5aad1e9bdd8bdca060248075bb79a8fc09bfeeb7f193dfa` |
| `work/selftest-v3/results.json` | `e2c512cbae7461faf473c6f54f2b85bb321ba5c9e847fd60c4b58769e56b58fb` |

## 6. 边界与未完成

- 未获得完整官方输入/common 契约，未运行官方固定案例或真实模型同条件 A/B；不声称 v3 官方分数、相对 v1 增益或固定案例通过率。
- 脚本只核验结构、显式来源身份并汇总外部实际响应；账本继承语义由 Agent 执行，本地 fixture 断言不能证明真实模型必然正确，也不能证明翻译或科学内容可靠。
- 未执行 Git 发布，计划 tag 的实际存在与匿名 HTTP 200 未验证；未执行 `playground submit --dry-run` 或平台提交，无 v3 attempt id。
- 若后续出现忠实内容丢失、统一清稿、越权编辑、错误源版本、额外澄清、未来信息泄漏或账本/元说明替代正文，回滚到完整 v1 包与冠军 commit，不回滚到 v2。
