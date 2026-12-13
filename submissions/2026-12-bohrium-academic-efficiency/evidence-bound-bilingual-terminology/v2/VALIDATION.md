# v2 简化验证记录

## 1. 版本与唯一变量

- 包：`outputs/v2/submission/`；tag `evidence-bound-bilingual-terminology-v1.1.0`；`GITHUB_URL.txt` 已更新。v1 目录保留。
- 用户给定基线：v1 attempt `158516` 最终 `80`，无分项摘要；v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`。本轮未评分。
- 唯一变量：C03 从预写 outcome/merges 的执行器夹具改为 request-only 输入 + Agent 独立维护决策 + 首次 raw + raw 后修订。C02 的 input/curation/revision-requests、6 collected/1 pending、5 个独立 DOI、21 条证据和引文不变；C01 输入不变。未换领域、未堆术语、未改评分方法。

## 2. C03 真实维护链

1. `cases/C03/input.json` 不含 `merges`、`source_merges`、`revisions`，6 项请求均无 `outcome`；旧 candidates/evidence/sources 与 v1 逐值相同。输入 SHA-256：`830abe4701fea710c26cd3f8c8f1b0a0ee27a7f371760f2ffef3fa4582a7dc81`。
2. Agent 阅读旧表、全部来源短引和证据后写 `work/C03-maintenance/maintenance-curation.json`；SHA-256：`7b3ee99c3a85bda09a40437dbf44ca69fe5d19d3dcd78c5ed69bd41d33a5c16d`。该文件无 revisions，不替换旧 candidates/evidence。
3. 在修订文件不存在时实际运行 raw，保存 `work/C03-maintenance/raw-output/`。run-log 为 `first_agent_maintenance_before_revision_review`、无 revision hash、`revisions_applied=false`；15 changes，QA 0 错误。
4. 实际阅读 raw terms/changes/run-log/summary/pending/sources 后，才写 `maintenance-revisions.json`；SHA-256：`e5ab88cf7f30ecbd742d067728983c4982ff41b8c87c54c1a87c41eed1e1b7de`。唯一修订把“批次影响”加入 T001 aliases，raw/final old/new 均保留。
5. final 为 16 changes；6 请求全落账，8 旧候选 = 6 collected + 1 pending + 1 merged old ID，6 来源入口 = 5 canonical + 1 alias。T007 仍 pending/missing，Haghverdi 仍 abstract_direct。
6. 实际阅读和逐项独立判断见 `work/agent-maintenance-session.md`。为守住 50 文件上限，过程文件留在 work，包内替换旧 C03 输入/final而不增加重复夹具。

## 3. 构建与独立 QA

实际执行 `python work/run_public_v2.py`；汇总 `work/public-run-result-v2.json`。raw 命令证据从实际保存的 run-log/result 恢复并明确标为“非本次重跑”，其余命令当次执行。

| 环节 | collected | pending | 独立来源 | 证据 | changes | QA 错误 |
|---|---:|---:|---:|---:|---:|---:|
| C03 raw + 独立 QA | 6 | 1 | 5 | 21 | 15 | 0 |
| C03 final + 独立 QA | 6 | 1 | 5 | 21 | 16 | 0 |
| C01 回归 + 独立 QA | 4 | 1 | 4 | 14 | 7 | 0 |
| C02 回归 + 独立 QA | 6 | 1 | 5 | 21 | 10 | 0 |

报告：`work/C03-maintenance/qa-raw-v2.json`、`work/qa-C03-v2.json`、`work/qa-C01-v2.json`、`work/qa-C02-v2.json`。各自 1 个 pending 警告是未完成学术补证提示，不是结构错误。C01/C02 的五件核心 JSON 与 v1 相等；C02 raw 的七件产物和 result 也与 v1 相等。

## 4. 自测、trace 与 preflight

- `python work/run_selftest_v2.py`：**20 运行、20 通过、0 失败**，Windows Python 3.9.13；报告 `work/selftest-v2.json`。覆盖无答案输入、旧表不变、独立 curation、raw 顺序、五哈希、守恒、同 DOI 去重、pending、old/new、C01/C02 回归、篡改失败闭合和确定性。
- `work/traces/v2.jsonl`：**22 条记录**，角色仅 user/assistant/tool，全部 `reused=false`；含 8 个 raw/final/回归构建与 QA 命令及 20 项自测成功事件。本地 `work/trace-validation-v2.json`：valid=true、0 错误。
- 已实际执行 WSL 官方 `playground trace validate`：**valid=true、jsonl_events=22、usable_events=22**。这是 trace 校验，不是 dry-run 或提交。
- 已实际执行 shared `preflight_pkg.py --smoke`：`work/preflight-v2.json` 为 **ok=true、0 errors、0 warnings、50 files、347784 bytes**；只读包副本、初始空工作目录冒烟退出 0，`result.json` 有效。

## 5. 边界

结构 QA、自测和冒烟不等于专家语义审查。Haghverdi 只读摘要/元数据，其他全文来源只读记录的小节；T007 尚缺本体定义和映射。无公平 A/B，不声称质量、效率、稳定性或分数增益。未执行 Git、公开推送、匿名 URL 验证、dry-run 或平台提交；无 v2 attempt、官方分数或平台反馈。
