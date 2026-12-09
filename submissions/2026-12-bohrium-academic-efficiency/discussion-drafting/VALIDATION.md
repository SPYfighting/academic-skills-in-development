# 首次基线实际测试记录

日期：2026-12-09。环境：macOS arm64，Python 3.12.14。未访问平台提交接口，未使用 Vouch 凭据，未执行 `git push`。

## 1. 代表性合成集成测试

从题目根目录执行：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/tests/run_representative_tests.py
```

最终结果：`PASS commands=13 assertions=6`。

- 英文案例：`discover → register → check` 全部退出 0；71 词、2 段、4 条证据绑定、5 条来源分层，`status=success`，0 error，0 warning。正文直接陈述组间计数与任务范围；未验证的实施细节疑问标为 omitted；未来预登记建议保持未来状态。
- 确定性：对英文案例重复 `check`，`result.json` 字节一致，SHA-256 `e008d26f466ddb253f5d2e7ec06d98591d54e7affcd221bc80f05dc82ffb9a83`。
- 中文案例：完整流程退出 0；按 CJK 字符加拉丁词计 152，2 段、4 条证据绑定、6 条来源分层，`status=success`，0 error，0 warning。阴性结果“未观察到完成时间差异”和真实任务边界保留，待核实样本问题未写成缺陷。
- 超长案例：最终 `check` 退出 2，71 词超过测试上限 20；同时测试范围自身 min 45/max 20 冲突也被报告；保留结构化 `status=failed` 的 `result.json`。
- 损坏 JSON：`discover` 退出 2，保留 `status=unable_to_determine`、空正文和具体解析错误，不编造讨论。
- 非逐字/伪造证据引文：`register` 退出 2，报告 quote 不属于来源，未交付 `discussion.md`。

完整命令、绝对路径、退出码与 stdout/stderr：`work/tests/test.log`。机器可读断言：`work/tests/test-results.json`。合成输入、草稿、台账和输出：`work/tests/runs/`。这些正式测试答案仅用于本地验证，不在 `outputs/`。

## 2. 最小示例发现

执行过：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/submission/scripts/discussion_tool.py \
  discover outputs/submission/examples/minimal_case/case.json \
  --input-root outputs/submission/examples/minimal_case \
  --work work/tests/minimal-discovery/work \
  --out work/tests/minimal-discovery/output
```

退出 0，识别 `case_id=SYNTH-MINIMAL` 与 `$.output_contract`。随后修正目录编目边界：排除 `case_id` 和 `output_contract` 作为科学证据来源；代表性集成测试最终显示英文案例只登记 5 个真实材料来源。

## 3. 提交包约束检查

执行：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/submission/scripts/discussion_tool.py \
  package-check --root outputs/submission
```

最终结果：14 个文件，总计 74,441 bytes，0 error。检查覆盖必需文档、SKILL frontmatter 基本字段、SUBMISSION 三标题、UTF-8、NUL、符号链接、高置信度凭证形态、50 文件/单文件 500 KiB/总 2 MiB 限制。

日志：`work/tests/package-check.log`。逐文件大小和 SHA-256：`work/tests/package-inventory.json`。

核心文件在最终检查时的 SHA-256：

- `scripts/discussion_tool.py`：`3e5460425985952d650e9a8d9b1fda8de4374f10bfe1009cddd9b0ede51db747`
- `SKILL.md`：`71b7b8a86fb9f4704b130064f4736aa042a7b211cd56419baa81070836a0d330`

## 4. 开发中发现并修正的问题

- 初次 `py_compile` 在 `outputs/submission/scripts/__pycache__/` 生成 `.pyc`，包检查按预期判定非 UTF-8；已核实绝对路径后删除该文件和空目录，后续所有运行使用 `PYTHONDONTWRITEBYTECODE=1` 或 `python3 -B`。当时 `SUBMISSION.md` 尚未创建，补全后包检查通过。
- 扩展失败路径测试时，测试脚本一处换行编辑导致 `root` 未定义；已修正测试脚本并重跑，最终 13 条命令和 6 组断言全部通过。该错误发生在 work 测试驱动，不是提交的运行时辅助脚本。

## 5. 未完成的验证与限制

- 固定 C01—C03 和本题公共输出文档因无 Vouch 凭据未获得；没有官方 DeepSeek Harness 运行、平台 dry-run、attempt、分数或远程作品页验证。
- 测试是合成集成测试，不是科学基准；不能证明隐藏案例的内容质量、事实完整性或 V 改进幅度。
- 词汇扫描存在误报/漏报；引文逐字匹配不证明主张为真；来源状态、因果力度和完整性仍由模型语义审查。
- 机器字数范围只识别文档列出的常见键和显式范围；纯自然语言要求由模型读取。复杂嵌套材料虽保留 raw case，但自动目录可能需要模型根据 JSON path 回查。
- 指定 GitHub URL 已写入；因禁止 push，未验证远程分支目录是否已公开存在。
