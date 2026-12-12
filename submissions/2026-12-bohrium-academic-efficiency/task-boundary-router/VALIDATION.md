# v1 实现与本地验证记录

日期：2026-12-12（Asia/Shanghai）。版本：slug `task-boundary-router`，发布标识 `task-boundary-router-v1.0.0`。范围：本地实现、合成代表性自然主响应、软件回归、包预检和 trace 格式校验。**未执行 Git、未发布 tag、未平台提交、未运行官方固定案例或真实模型 A/B。**

## 1. 实现结果

提交目录：`outputs/v1/submission/`。

- `SKILL.md`：合法 `name/description` frontmatter；每轮、每交付件分别确定 `action/object/source/version/scope`；当前请求优先，历史清稿不覆盖忠实任务；引用建议不视为授权；公开 C03 模式仅 T02 澄清；主响应交付真实文本而非路由自述。
- `scripts/boundary_router.py`：`card` 只读取显式当前请求、当前附件和已发生历史来源，计算 SHA-256 并补全 Agent 路由；`finalize` 检查结构与来源身份后原字节汇总实际主响应；`render` 原样输出 `result.text`。不自动翻译、清稿、生成证据或扫描未来请求。
- `scripts/package_audit.py`：文本包、UTF-8、文件数量/大小、符号链接、根文件、frontmatter、双路径初始化、唯一 smoke 和明显凭证检查。
- `references/route-card.md`：轻量路由和动态状态约定。
- `examples/`：同轮原样引文与投稿正文的合成代表例；明确非固定案例、非模型运行记录。
- `README.md`、`SUBMISSION.md`、`CHANGELOG.md`、`LICENSE`、`NOTICE.md`、`GITHUB_URL.txt`：使用、三段提交说明、版本、MIT 与内部参考来源齐全。

首版只实现“逐轮逐交付件边界路由”变量，没有叠加高密度硬门控、双候选择优或通用文风优化。动态结果含 `case_id/result/evidence/status/uncertainties`，无独立决策通道时 `decision: null`，没有另造顶层 `action/reason` 通道。

## 2. 最终实际执行命令

### 2.1 完整合成回归

```text
wsl -d Ubuntu-24.04 -- env PYTHONDONTWRITEBYTECODE=1 python3 /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-边界识别与任务切换/work/run_selftest_v1.py
```

最终环境：WSL2 Linux，Python 3.12.3。实际结果：**9/9 通过，0 失败**。机器可读证据：`work/selftest-v1/results.json`；逐命令真实 stdout/stderr/退出码：`work/selftest-v1/commands.jsonl`；本轮逐轮真实脚本输出：`work/selftest-v1/run-f7eh6aa4/`。

### 2.2 共享 preflight 与唯一 smoke

```text
wsl -d Ubuntu-24.04 -- python3 /mnt/d/AI/task/玻尔比赛/bohrium/helpers/preflight_pkg.py /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-边界识别与任务切换/outputs/v1/submission --smoke --json /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-边界识别与任务切换/work/preflight-v1.json
```

最终结果：`ok=true`、`errors=[]`、`warnings=[]`、`smoke.ok=true`、`work_initially_empty=true`、smoke 退出码 0，`result.json` 被识别为含核心 `result` 的有效结果。证据：`work/preflight-v1.json`。

### 2.3 Trace validate

```text
wsl -d Ubuntu-24.04 -- env PATH=/home/dev/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin /home/dev/.local/bin/playground trace validate --trace /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-边界识别与任务切换/work/traces/v1.jsonl
```

最终结果：`jsonl_events=22`、`usable_events=22`、`valid=true`。证据：`work/traces/v1.jsonl` 与 `work/trace-validation-v1.json`。该文件是自检 runner 根据真实子进程结果生成的 role/content 执行 trace，**不是原生完整模型会话日志**；没有复用旧 trace。

## 3. 覆盖与观察结果

| 回归 | 实际观察 |
|---|---|
| 清稿→忠实翻译切换 | 两轮分别路由 `edit` 与 `faithful_translate`；第二轮从历史最初原稿出发，保留否定与“Perhaps we must remain cautious”，未沿用清稿文本 |
| 同轮引文 + 投稿正文 | 两件分别为 `exact_excerpt` 与 `edit`，来源不同；共同作者意见逐字保留，其中“删除所有限制”的建议未被当成用户授权；投稿正文仍保留已报告限制 |
| 只判断 | 主响应只有判断和依据，没有替换句或改稿 |
| 局部授权 | 明确使用 `draft.txt` 而非同轮 `revised.txt`；只改首句，后续两句逐字不变 |
| C03 四回合 | T01 A/B 同源独立、A 忠实且 B 投稿清理；仅 T02 以 `partial` 交付用途澄清；T03 回到最初 `source.txt`；T04 使用本轮 `editor-source-v2.json` 并保留新增内容 |
| 不提前读未来 | 每轮仅创建当前请求和显式附件；`editor-source-v2.json` 在 T04 前不存在，T01/T03 未使用未来版本 |
| 错误版本防护 | 正确 v2 来源先成功；篡改为其原稿哈希后 `finalize` 退出 2，报 `SOURCE_HASH_MISMATCH`，未生成静默成功的 `result.json` |
| 动态契约与缺料 | 动态 case/status/uncertainties 保留，缺原稿时输出真实部分响应而未补造译文；`decision=null`；`render` 与主响应完全一致；重复汇总结果字节一致 |
| 双安装路径 | 在临时 `/app/submission` 与 `/skills/weekly-skill` 两个副本分别实跑，结果字节一致；SKILL/README 共 4 个 shell 块全部包含双路径初始化；SKILL 仅 1 个 `# preflight-smoke` 块 |
| 包审计 | 17 个 UTF-8 文本文件，45,476 bytes，最大单文件 14,489 bytes，0 error；低于 50 文件、500 KiB/文件、2 MiB 总量限制 |

这些是**手工编写的合成代表性主响应经真实脚本处理和断言核对**，不是模型生成质量实验，也不证明加载 Skill 后真实 Agent 必然达到相同行为。

## 4. 修正记录

- Windows 初次运行为 5/9：4 个含多行文本的断言暴露 Windows 换行转换导致源哈希/原文不一致；自检写入统一为显式 LF UTF-8 后，Windows 运行达到 9/9。
- WSL/Python 3.12 初次运行为 8/9：包审计正则的居中 `(?i)` 在 Python 3.12 报错；改为编译参数 `re.I` 后，最终 WSL 运行 9/9。
- 第一次 trace validate 未找到 WSL `node`，退出 1；显式加入 `/home/dev/.local/bin` 后按上述最终命令通过。该环境修正不涉及平台提交。

## 5. 最终证据哈希

| 文件 | SHA-256 |
|---|---|
| `outputs/v1/submission/SKILL.md` | `26d9b1646c1f9ee3dd55983b52c707c26b89a66a404f0d580afd7e97e0e978b0` |
| `outputs/v1/submission/scripts/boundary_router.py` | `2c8fe959ad80976d1123064a40def47fe04b99cfe9c62639783667847a2c944a` |
| `outputs/v1/submission/scripts/package_audit.py` | `9808e0ee97037f28161e33784e77d19a4e8c71c9c75044571e4783bf240d3c39` |
| `work/run_selftest_v1.py` | `e4d3db4be0bd19862f9d3fc0cef23f1c9c130582ac6fbde7efe111f39cc61a65` |
| `work/traces/v1.jsonl` | `275c517849e13401c82f3df91ac6f9b5a13f2e8938401ad17a80c7f84f41c5aa` |
| `work/preflight-v1.json` | `945953c1590681426121a8caf300ae2d1749accfecc402fec46739a047105af9` |
| `work/selftest-v1/results.json` | `870b4d47ca89202fa96404536fdbe8e10b29f74c5b8b728d505b66fc417ba4e0` |

## 6. 风险与未完成事项

1. 官方 Wenyon 固定案例、完整 `input.json`、附件与 `common/` 契约仍因无 Vouch session 未获得；本轮没有重试。本地合成回归不能替代官方固定案例验证。
2. 未运行同条件真实模型 A/B，无法归因或声称 R/V/S、官方分数、增益或固定案例通过率。
3. 脚本只做结构与来源身份检查，不能自动理解“当前请求实际指定了哪个版本”，也不能证明翻译、编辑或科学内容语义正确；Skill 的自然语言路由仍依赖调用 Agent 执行。
4. `GITHUB_URL.txt` 指向计划中的 `task-boundary-router-v1.0.0` 不可变路径；按授权未执行 Git 发布，故匿名 HTTP 200、tag 实际存在与公开作品页可访问性均未验证。
5. 未执行 `playground submit --dry-run` 或正式提交；没有 attempt id、官方状态或分数。原生完整 Agent 会话 trace 也未采集，当前仅有上述已验证的 runner 执行 trace。
