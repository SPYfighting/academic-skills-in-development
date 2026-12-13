# v3 验证记录：证据覆盖与校准排序

日期：2026-12-13（Asia/Shanghai）  
范围：实现者代表性聚焦自验一次；不 Git、不平台提交、不多轮独立审核。合成数据只验证实现行为，不是官方案例、标注或分数。

## 1. 基线与版本绑定

- 包：`outputs/v3/submission`。
- 直接来源：`outputs/v1/submission`，v1.0.0，发布 commit `e145c63`，tag `literature-screening-ranking-v1.0.0`。
- 当前冠军：v1 attempt `156824`，67/100，`scoreIsFinal=true`。
- v2 attempt `157285` 最终 65.6667/100，`scoreIsFinal=true`，delta −1.3333；v3 未沿用 v2 的非阻断交付/异常退出改动。
- v3 包版本 1.2.0；`GITHUB_URL.txt` 的计划不可变 tag 为 `literature-screening-ranking-v1.2.0`。按授权未创建或发布 tag。
- 功能变量仅为直接证据定位、证据覆盖和置信度校准排序。候选发现、raw/题录保留、标签体系、去重/版本分组、输出顶层和记录键、score_components 键、评分公式结构、tie 规则与 CLI partial/error 退出语义保持 v1。

## 2. 环境

- Windows Python：3.9.13（本地 unittest 与 CLI 回归）。
- WSL Ubuntu-24.04 Python：3.12.3（共享 preflight/smoke）。
- Playground CLI：0.1.61（trace validate）。
- 提交脚本仅用 Python 标准库；未安装依赖、未联网调用模型或数据库。

## 3. 聚焦合成回归

命令（题目目录）：

```powershell
python work/run_selftest_v3.py
```

最终结果见 `work/selftest-v3-result.json`：**17 tests，0 failures，0 errors，successful=true**。

首轮曾为 17 tests / 1 failure / 0 errors：实现返回重复引文的第二个起点 32，而测试误写为 34。修正测试的字面预期后，完整套件一次复验通过；未为实现通过而放宽行为断言。

| 代表面 | 已验证行为 |
|---|---|
| 完整题录正例 | 3/3 记录守恒；raw/original 与输入相等；title/year/DOI/authors 保留；完整硬证据 coverage=1、calibrated confidence=0.95 |
| 证据 locator | 每个有效片段按 record_id/field/Unicode code-point start/end 回跳原文；重复片段 all_starts=[0,32]；伪造 start=999 不被采用 |
| 缺摘要/全文反例 | 未提供信息保持 uncertain；hard_coverage=0、evidence_completeness=0、confidence=0；缺摘要显式列入限制 |
| 缺全文伪造排除 | 空证据不能支持 not_met；exclude 降为 uncertain 并留下 QA error |
| 缺全文边界排除正例 | 标题明确 `Neonatal animals` 可作为成人硬条件的直接不匹配；coverage=0.5，0.98 自报校准为 0.49 |
| 边界纳入 | direct inclusion 有一个硬条件 uncertain 即降级，coverage=0.5 |
| 边界排除 | 没有直接硬条件 not_met 时 exclude 降级；soft-only 条件同样不能无硬反证排除 |
| uncertain 引文 | 引文可保留为上下文，但不计决定性覆盖；示例 hard_coverage=0.5、全条件覆盖=1/3、confidence=0.4 |
| not_met 覆盖 | 有直接反证时计入证据覆盖；排除例 hard_coverage=1、全条件覆盖=2/3 |
| 校准排序正反例 | 同层完整证据/自报 0.6 排在缺证据/自报 1.0 前；后者校准为 0.5，分数严格更低 |
| 相关性非质量 | citations=99999、期刊名等原始字段仍保留，但不改变 score 或 score_components |
| 并列 | 同分共享 tie_group；重复运行结果哈希一致；输入倒序后仍按 title/DOI/id 得 `a,z` |
| v1 架构对照 | 输出顶层键、记录键、score_components 键及 duplicate_groups 与当前 v1 相同；4 条含重复记录守恒、canonical=3 |
| CLI/契约 | 三件产物可读；成功返回 0；partial 仍返回 1；空集不掩盖缺失契约字段 |

辅助脚本：`work/run_selftest_v3.py`；包内最小示意输出已由 v1.2.0 重新生成到 `examples/output.example.json`。生成时出现的两个非包内预期 sidecar 已在核验精确路径后删除，最终包仍为 11 文件。

## 4. 共享 preflight 与 smoke

实际命令（WSL 路径等价于题目目录）：

```bash
python3 bohrium/helpers/preflight_pkg.py outputs/v3/submission \
  --smoke --json work/preflight-v3.json
```

结果见 `work/preflight-v3.json`：

- `ok=true`，`errors=[]`，`warnings=[]`。
- **11 files，73,521 bytes，max_file_bytes=37,435**。
- `smoke.ok=true`，`work_initially_empty=true`，`exit_code=0`。
- 在空工作目录、只读 Skill 副本上运行包内合成例；3 条记录守恒，排序 `demo-1/demo-2/demo-3`；有效证据都有 locator；`result.json` 含 records/ranking，QA/CSV 均生成。
- 最终包自定义 manifest SHA-256：`ffc23bb08249edd84a929aa5fa0e6936f665e6c87a85157fe2b33029ddffc766`。算法：按绝对路径排序，将每文件 `sha256 + 两个空格 + POSIX相对路径` 以 LF 连接（末尾无 LF），再对 UTF-8 字节做 SHA-256；它不是平台 bundle hash。

## 5. 当前 trace 校验

当前 trace：`work/traces/v3.jsonl`。

直接 WSL 首次命令因非登录进程 PATH 中无 Node 而退出 1：`/usr/bin/env: ‘node’: No such file or directory`。诊断后确认登录 shell 可见 `/home/dev/.local/bin/node` 与 `playground`，改用：

```bash
wsl -d Ubuntu-24.04 -- bash -lc 'playground trace validate --trace <v3.jsonl>'
```

最终真实输出：**format=jsonl，jsonl_events=9，usable_events=9，valid=true**。该 trace 记录本轮分支、实现、首轮测试失败及修正、最终自验、preflight 与 trace 校验，不是复用 v1/v2 trace。

## 6. 明确未做与结论边界

- 未执行 Git commit/tag/push，故 v1.2.0 链接只是计划中的不可变地址；未声称匿名 HTTP 200。
- 未 dry-run、未平台提交、未消耗剩余 3 次机会；保守配额仍 2/5。
- 没有 v3 attempt、bundle hash 或官方分数；不能声称超过 v1=67。
- 脚本可核验引文是否为输入精确子串及其位置，但“该引文是否语义上直接回答条件”仍依赖 Harness Agent，文档已明确此限制。
- 本轮未进行多轮审核或全量对抗审核；以上结论只对应实际执行的聚焦测试、共享 preflight/smoke 和 CLI trace validate。
