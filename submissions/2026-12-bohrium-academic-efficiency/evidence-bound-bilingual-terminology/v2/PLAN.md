# v2 假设卡：C03 真实 Agent 维护链

## 基线与范围

- 基线：v1 attempt `158516` 最终 `80`，无分项摘要；v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`。这些数字是用户提供的既有记录，本轮不重新评分。
- 产物基线：`outputs/v1/submission/` 已完整复制到 `outputs/v2/submission/`，v1 保留不变。
- 目标 tag：`evidence-bound-bilingual-terminology-v1.1.0`；仅更新本地 `GITHUB_URL.txt`，不 Git、不发布、不平台提交。

## 唯一变量

只把 C03 从“输入预写 `outcome`/`merges`/`source_merges`/`revisions`，脚本执行”改为“冻结旧表、来源、证据和无答案维护请求；Agent 阅读后独立形成 maintenance curation；先真实运行 raw；阅读 raw 后形成哈希绑定 revisions；再运行 final”。C02 的 6 collected/1 pending、5 个独立 DOI、21 条证据及既有引文不变；C01 业务输入、领域、术语数量目标和评分方法不变。不扩术语、不做 A/B、不声称分数或质量/效率增益。

## 可检验假设与验证

1. C03 公开输入不含最终 `outcome`、术语/来源合并计划或 revisions；旧 `candidates`、`evidence`、`sources` 与 v1 逐值相同。
2. 独立 `work/C03-maintenance/maintenance-curation.json` 绑定输入哈希，记录六项请求的 Agent 决策；raw 运行时不存在/不传入 revisions，输出保留完整七件账本及 result。
3. raw 先于 revisions；`work/agent-maintenance-session.md` 记录实际阅读、独立判断和 raw 后复核。final 的每处字段修订保留 old/new，raw/final 绑定同一 input/curation。
4. C03 保持 6 collected、1 pending、5 个独立来源、21 条证据；8 个旧候选 = 6 collected + 1 pending + 1 merged old ID，6 个来源入口 = 5 canonical + 1 alias，6 个请求全部落账。
5. 聚焦执行 C03 raw/final/独立 QA 和 C01/C02 回归，全部 QA 0 错误；运行针对新链的简化自测、当前 `work/traces/v2.jsonl` 本地与 WSL CLI validate、shared preflight `--smoke`。提交包不超过 50 文件。

## 风险与回滚

- 风险：为保存 C03 raw 而超过 50 文件。处理：过程性 maintenance curation、revisions、raw 和 QA 保存在 `work/C03-maintenance/`；v2 包内替换原 C03 输入/最终输出，不复制一套冗余夹具。
- 风险：外部 raw 路径或哈希绑定错误导致复跑失败。处理：QA 失败闭合，修正后只重跑受影响链；不手改 final 冒充执行结果。
- 风险：脚本通用改动影响 C01/C02。处理：二者输入和语义快照不动，逐项回归并比较核心产物；若出现非预期变化，回滚到 v1 脚本，仅保留 C03 必需的最小分支。
- 核心失败：输入仍带答案、raw 实际应用 revisions、旧 ID/候选/来源入口丢失、同 DOI 重复计源、pending 被静默收录、引文/DOI改动或 QA 非零。发生时任一即不交付 v2，回滚目标为完整保留的 v1；不删除 v1。

## 停止边界

仅实现者代表性自验和一次聚焦检查，不多轮审核；不执行 Git、匿名链接验证、dry-run 或平台提交。官方分数仍只有用户给定 v1=80，v2 无官方评分。
