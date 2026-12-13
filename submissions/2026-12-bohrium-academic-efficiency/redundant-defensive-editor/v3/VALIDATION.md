# v3 实现与聚焦验证记录

日期：2026-12-13（Asia/Shanghai）。计划发布标识：`redundant-defensive-editor-v1.0.3`。提交目录：`outputs/v3/submission/`。

## 1. 基线与实现范围

- 冠军基线：v2 / v1.0.2，attempt `156927` 最终 **71.08/100**；v1 attempt `156177` 为 **5/100**。v2 tag `redundant-defensive-editor-v1.0.2`，发布 commit `670625a`。
- 仅将 `outputs/v2/submission/` 复制到 `outputs/v3/submission/`。唯一语义变量是：删除堆叠元话语/重复防御前，保护会改变因果强度、适用范围、样本/条件、统计不确定性、相关非因果及探索性/已证实边界的限定语。
- 保留 v2 的无据疑虑、普遍性预设否认、重复空泛退让和通用防御填充删除规则；保持完整正文、最小编辑、零修改、原文事实与数字、阴性结果、授权范围及锁定文本要求。不引入新风格目标或自动正文改写器。
- `scripts/finalize.py` 与 v2 **字节一致**，SHA-256 均为 `016ebb85c9cf71e3cb0dae639b6e7652e0457d905a3e9ba5fbcf4d80bc063f54`。`LICENSE` 亦未改；实际修改为 `SKILL.md`、`references/editing-workflow.md`、`README.md`、`SUBMISSION.md`、`CHANGELOG.md`、`GITHUB_URL.txt`、`NOTICE.md`。
- 为满足共享 preflight，`SKILL.md` 增加 `/skills/weekly-skill` → `/app/submission` 双路径和唯一空目录 smoke；这是交付兼容性调整，不改变编辑判断。
- `GITHUB_URL.txt` 已指向**计划 tag** `redundant-defensive-editor-v1.0.3`。本轮未执行 Git、发布、匿名链接检查、dry-run 或平台提交，无 v3 attempt，保守配额保持 **2/5**。

假设、风险和回滚条件见 `work/v3-假设卡.md`。

## 2. 聚焦合成回归

最终实际命令：

```text
wsl -d Ubuntu-24.04 -- env PYTHONDONTWRITEBYTECODE=1 python3 /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-去除冗余防御性表达/work/run_selftest_v3.py
```

环境：WSL2 Linux；Python 标准库。最终结果：**9/9 通过、0 失败**。机器可读证据：`work/selftest-v3/results.json`；最终运行目录：`work/selftest-v3/run-5mufng3r/`；六组原稿、合格完整稿和绝对化差异稿：`work/selftest-v3/semantic-fixtures.json`。

| 检查 | 实际观察 |
|---|---|
| 相关非因果 | 完整稿保留 `In this cohort`、`was associated with`、`does not establish causation`；纯元话语删除；`X caused an increase in Y` 差异稿被拒绝 |
| 小样本与统计不确定性 | 保留 `n = 12`、`4.2`、`95% CI`、`−1.0 至 9.4` 和“估计不精确”；数字 token 与原稿一致；“治疗使结局改善”差异稿被拒绝 |
| 条件限制 | 保留 `Under hypothermic conditions` 和 `adults older than 65 years`；删除普遍适用预设否认；无条件/年龄的绝对稿被拒绝 |
| 探索性结果 | 保留“探索性”“提示可能获益”“生成假设”；“证实获益、结论已经确立”差异稿被拒绝 |
| 纯冗余堆叠 | 删除三句空泛退让；完整保留 `18% (9/50)`、`12% (6/50)` 及 A/B 比较对象；省略精确数字和分母的差异稿被拒绝 |
| 否定与数字 | 保留“无统计学显著性”、`3.1 vs 2.8`、`p = 0.18` 和“未检出获益”；“两组等效、次要结局不受影响”差异稿被拒绝 |
| 完整交付 | finalize `status=success`，3 份材料进入 evidence；`result.text` 与完整 `revised.md` 一致，changes 含材料锚点，QA 通过 |
| partial 与坏输入 | 动态必填 `review_status` 缺失时为 partial 且保留完整正文；空正文为 partial；缺失 case 的 inspect 返回非零 |
| v2 完整性 | finalize 与 v2 字节一致；包文件集合与 v2 相同（9 个）；v2 删除规则、完整正文和零修改仍在；唯一 smoke 与新限定指导存在 |

所有输入和合格/差异修订稿均为**手工编写的合成验收 fixture**，不是模型生成编辑、官方 C01–C03 或 A/B 结果。9/9 证明这些 fixture 断言和真实 finalize 子进程行为，不证明真实模型在隐藏案例上的语义表现或官方增益。

## 3. 共享 preflight --smoke

最终实际命令：

```text
wsl -d Ubuntu-24.04 -- env PYTHONDONTWRITEBYTECODE=1 python3 /mnt/d/AI/task/玻尔比赛/bohrium/helpers/preflight_pkg.py /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-去除冗余防御性表达/outputs/v3/submission --smoke --json /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-去除冗余防御性表达/work/preflight-v3.json
```

最终结果：`ok=true`、**0 error / 0 warning**；**9 个 UTF-8 文本文件、26,244 bytes、最大单文件 7,649 bytes**。`smoke.ok=true`、`work_initially_empty=true`、退出码 **0**；导出 `status=success`、`missing_contract_fields=[]`，`result.json` 被识别为含核心 `result` 的有效结果。证据：`work/preflight-v3.json`。

## 4. 当前 trace 与 CLI validate

最终实际命令：

```text
wsl -d Ubuntu-24.04 -- bash -c 'env PATH=/home/dev/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin /home/dev/.local/bin/playground trace validate --trace /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-去除冗余防御性表达/work/traces/v3.jsonl > /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-去除冗余防御性表达/work/trace-validation-v3.json'
```

当前 `work/traces/v3.jsonl` 由本轮 runner 根据实际测试和子进程结果生成，未复用 v1/v2 trace。Playground CLI 结果：**22/22 usable、`valid=true`**。证据：`work/trace-validation-v3.json`。它是 role/content 执行 trace，不是原生完整模型会话日志。

## 5. 最终证据哈希

| 文件 | SHA-256 |
|---|---|
| `outputs/v3/submission/SKILL.md` | `202756db53e1f6d10614180224c28087f969bcffad511256bbc22fbc413c447d` |
| `outputs/v3/submission/references/editing-workflow.md` | `851cb104e11b5a83f1a05f08ac4e6eae4ba3bcaaa8baec57780caa5d125104d1` |
| `outputs/v3/submission/scripts/finalize.py` | `016ebb85c9cf71e3cb0dae639b6e7652e0457d905a3e9ba5fbcf4d80bc063f54` |
| `outputs/v3/submission/SUBMISSION.md` | `34d136ef700a2f72a82a432a3b1aa3079c5359cd6110d1a02ed4ee1c1ddab4d7` |
| `work/run_selftest_v3.py` | `90aa735199ff487907caeb93736d92f62334a0fb76f4e4c2b85f473261e7c648` |
| `work/traces/v3.jsonl` | `4e16cbf83c543bcdffbb28b6419d75d9606bddc4106f0fc2a4658c090326dc6c` |
| `work/preflight-v3.json` | `16463e9b243693a25041bc5e463269f6728756fd7c7d7eb519e1d0b76e209875` |
| `work/trace-validation-v3.json` | `6f385e11e2a5a5f38f918abc02f30d81b6a7ad348ed89657e7b13fdbca8698b3` |
| `work/selftest-v3/results.json` | `4cc2cabbbb06fdcc5fc8f21126ff5a865751f76c6956fecc1baefc3237e30212` |

## 6. 边界与未完成

- 未获得固定官方案例，未运行真实模型同条件 A/B；不声称 v3 官方分数、相对 v2 增益或固定案例通过率。
- 计划 tag 尚未由本任务创建或发布，`GITHUB_URL.txt` 的匿名 HTTP 200 未验证；不代表链接当前已存在。
- 未执行 `playground submit --dry-run` 或正式提交；v3 无 attempt id，官方冠军仍为 v2 attempt `156927`。
- 若后续出现因果升级、范围扩大、样本/统计边界丢失、探索性升级为证实、否定/数字改变，或纯冗余删除退化，回滚到完整 v2 冠军包与 `redundant-defensive-editor-v1.0.2`。
