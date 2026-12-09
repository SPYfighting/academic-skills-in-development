# v2 验证记录

日期：2026-12-09。环境：macOS / Darwin 25.5.0 arm64，Python 3.12.14。所有命令均从题目根目录执行。未提交平台、未执行 dry-run、未执行任何 git 命令、未请求或重试 Vouch。

## 1. 审计依据与公开信息边界

- 题面 `resources/task.md` 明确公共输出要求位于 `environment/common/`，并要求 `/app/output/result.json` 等统一输出。
- v1 代码 `command_discover` 在没有 inline contract 时写入 `discovery_warnings`；`command_check` 将其全部放入 `uncertainties`，据此把无其他错误的运行标为 `partial`。
- 公开 attempts 列表只读保存于 `work/public-attempts-v2.json`：共返回 41 条；最高为 attempt 146381（76.6667），其公开评分摘要仍只有通用文本。`GET /api/attempts/146381/trace` 返回 HTTP 200、空数组 `[]`；未得到可用公开包/轨迹，不据此推断实现或失分原因。若探测路径返回 404，未将其当作作品证据，也未绕过访问控制。
- v2 选择完全基于上述本地可复现缺口；没有复制公开 attempt 代码或文本。

## 2. v1 全量回归（v1 对 v1）

实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v1 \
  2>&1 | tee work/v2-tests/v1-regression-console.log
```

结果：退出 0，`PASS commands=13 assertions=6`。

- 英文完整链：71 词、2 段、4 条证据绑定，`success`、0 error、0 warning；待核实问题未写成缺陷。
- 中文完整链：按 CJK 字符加拉丁词计 152、2 段、4 条证据绑定，`success`；保留阴性结果与真实设计边界。
- 确定性：重复 `check` 的 `result.json` 字节一致，SHA-256 `fd1774f0b9f813af1ad62c96d2406f5bd92c1c5a5ee5c386a28379fdca729615`。该哈希对应本轮新工作目录，不与首次记录中不同路径下的哈希混用。
- 超长：最终 `check` 退出 2，`status=failed`，报告超过最大值。
- 坏 JSON：`discover` 退出 2，保留 `unable_to_determine` 和空正文。
- 非逐字/伪造引文：`register` 退出 2，不交付讨论。

机器记录：`work/v2-tests/v1-regression/test-results.json`；完整命令/stdout/stderr：`work/v2-tests/v1-regression/test.log`。

## 3. v1 全量回归（同一套件对 v2）

实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v2 \
  2>&1 | tee work/v2-tests/v2-regression-console.log
```

结果：退出 0，`PASS commands=13 assertions=6`，上述六组全部通过。重复 `check` 字节一致，SHA-256 `1ca138022de4d16e11d5d76b84bc3f2988d40b3c94b82fa38db6b484c843e686`。

测试驱动原样动态加载 `work/tests/run_representative_tests.py`，仅将 helper 路径切换到 `outputs/v2/submission/scripts/discussion_tool.py`、将产物重定向到 `work/v2-tests/v2-regression/`；没有删减或重写原断言。由此确认 inline 契约、科学正文/证据结构、计数、确定性与三条原故障路径未回归。

机器记录：`work/v2-tests/v2-regression/test-results.json`；完整日志：`work/v2-tests/v2-regression/test.log`。

## 4. 公共契约中英 A/B 与新增故障路径

实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py \
  2>&1 | tee work/v2-tests/contract-ab-console.log
```

结果：退出 0，`PASS commands=15 assertions=3 elapsed=1.246s`。耗时只覆盖本地确定性 Python 子进程，不是模型工作流或官方 Harness 的 900 秒预算测量。

测试布局使用 `input/cases/C01/input.json` 与真实命名的 `input/common/output-requirements.md`；case 不含 inline `output_contract`。所有研究材料、正文与 registry 都是 v1 套件中的自备合成数据，正式答案只写到 `work/v2-tests/contract-ab/`。

| 同一输入 | v1 实际状态 | v2 实际状态 | 对比断言 |
|-|-|-|-|
| 英文 + 公共契约文档 | `partial`，复现旧 warning | `success`，`uncertainties=[]` | 正文、evidence 完全一致；v2 记录 1 个文档路径和 discovery note |
| 中文 + 公共契约文档 | `partial`，复现旧 warning | `success`，`uncertainties=[]` | 正文、evidence 完全一致；计数与外层字段通过 |
| 英文，结构化契约和公共文档都缺失 | 不适用 | `partial` | 保留 `No output_contract or common output-requirements.md...` warning，不错误升级为 success |

五组运行都执行 `discover → register → check`，共 15 条命令，退出码均符合预期。`result.json` 保持 `case_id/result/evidence/status/uncertainties`，`discussion.md` 只含正文。完整日志：`work/v2-tests/contract-ab.log`；机器断言及逐命令耗时：`work/v2-tests/contract-ab-results.json`。

本轮功能验证合计 **41 条辅助脚本命令、15 组断言，全部通过**（13 + 13 + 15；6 + 6 + 3）。

## 5. 差异范围核对

实际命令：

```bash
diff -ru --exclude='GITHUB_URL.txt' outputs/submission outputs/v2/submission \
  > work/v2-tests/v1-v2.diff
```

`diff` 返回 1（存在预期差异），非执行错误。完整差异见 `work/v2-tests/v1-v2.diff`。

- 运行时代码只改 `scripts/discussion_tool.py` 的契约文档识别、note/warning 分流、文档路径回写和版本号；`config.json` 仅版本号变化。
- 未改变 `references/evidence-protocol.md`、`references/defensive-review.md`、防御模式、三层来源分类、claim schema、字数算法、required artifacts 或模型写作步骤。
- 其他差异均为 `SKILL.md`、`README.md`、`SUBMISSION.md`、`docs/REVIEW.md`、`references/contract.md`、`NOTICE.md` 的同步说明以及新增 `CHANGELOG.md`。
- `GITHUB_URL.txt` 单独核对，第一行严格为：`https://github.com/SPYfighting/academic-skills-in-development/tree/discussion-drafting-v2.0.0/skills/evidence-bound-discussion`。

## 6. 最终提交包审计

实际命令：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v2/submission/scripts/discussion_tool.py \
  package-check --root outputs/v2/submission \
  2>&1 | tee work/v2-tests/package-check.log

PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/audit_package.py \
  2>&1 | tee work/v2-tests/package-audit.log
```

最终结果：

```text
root=.../outputs/v2/submission files=17 bytes=82614 errors=0
files=17 bytes=82614 max_file_bytes=35864 symlinks=0 errors=0
PASS strict UTF-8/text/count/size/symlink/secret/answer-artifact/URL audit
```

独立审计使用更严格的十进制上限：17 ≤ 50 文件；总计 82,614 ≤ 2,000,000 bytes；最大单文件 35,864 ≤ 500,000 bytes。全部 17 个文件可严格 UTF-8 解码，扩展名属于题面允许的文本类型，无 NUL/二进制、符号链接、缓存、VCS 内容、高置信度凭证形态或正式答案/运行产物（包内没有 `result.json`、`discussion.md`、`registry.json`、`evidence_ledger.json`）。逐文件大小和 SHA-256：`work/v2-tests/package-inventory.json`。

## 7. 未完成与限制

- 没有固定 C01—C03 输入、官方 DeepSeek Harness、真实模型运行轨迹或 v2 分数；不能声称官方三案已复现、内容质量提高或分数提高。
- 本轮唯一变量不是 900 秒工作流改造；1.246 秒仅为契约 A/B 的本地脚本执行时间，不能外推模型耗时。
- 公共文档被发现不等于模型已经语义遵守；Skill 明确要求读取 `task_files` 全文，`success` 仍不证明科学正确。
- v2 GitHub URL 已按要求写入，但禁止 git/push 且本轮不发布，未验证该 v2 tag 的远程公开可访问性；发布前仍需由获授权流程检查。
- 未进行平台 dry-run 或正式提交，attempts.md 中仅保留“本地候选”记录，配额仍保守按 1/5。
