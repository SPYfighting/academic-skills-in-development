# v3 验证记录：AI 特征语境判别

日期：2026-12-13（Asia/Shanghai）

## 范围与结论

- 基线：`outputs/v2/submission`，Skill v1.1.0；v2 attempt `157333` 最终 **67.6667/100**，v1 为 **65/100**。
- 本轮产物：`outputs/v3/submission`，Skill **v1.2.0**；计划 tag：`ai-feature-context-judge-v1.2.0`。
- 唯一功能变量：在既有 `handling_direction` 中校准 `保留 / 微调 / 重写 / 需证据`，不增加输出字段，不改变严格二元 verdict。
- 本地验证完成：**28/28 合成测试通过；preflight 13 文件、70,149 bytes、0 error、0 warning，smoke 通过；trace 7/7 有效**。
- 未执行 Git、未创建或推送 tag、未 dry-run 提交、未正式提交、未进行多轮审核；配额保持 **2/5**。tag 目前只是交付文档中的递增计划值，未声称已发布或可匿名访问。

## 1. 实现与契约保持

从 v2 复制后，新增 `references/action-calibration.md`，并更新 `SKILL.md`、`references/judgment-schema.md`、`README.md`、`SUBMISSION.md`、`examples/judgments.json`、`NOTICE.md`、`GITHUB_URL.txt`。`context_judge.py` 仅将 `VERSION` 从 1.1.0 递增为 1.2.0。

实际文件比较结果：

```text
context_judge_only_version_change: true
audit_package_unchanged: true
smoke_case_contract_unchanged: true
license_unchanged: true
```

既有 `case_id / result / evidence / status / uncertainties`、候选顺序与白名单、证据定位、锁定 span、异常导出和 QA 规则未改。四级动作是 `handling_direction` 字符串前缀，不是新增 verdict，也未新增会阻断交付的前缀硬门控。

## 2. 合成回归与动作覆盖

执行：

```powershell
python work\run_selftest_v3.py
```

最终结果见 `work/selftest-v3/results.json`：

| 指标 | 结果 |
|---|---:|
| 测试总数 | 28 |
| 通过 | 28 |
| 失败 | 0 |
| v2 既有回归 | 26 项保留并通过 |
| v3 新增 | 2 项并通过 |

新增覆盖：

1. **应保留**：方法编号承担真实顺序，`应保留 / 保留`，不因形式命中清理。
2. **轻度风格**：冗余强调后接受限关联结论，`应修改 / 微调`，只处理局部提示，保留`可能`、关联、研究对象与谨慎语气。
3. **严重模板化**：整个候选为无信息价值模板，`应修改 / 重写`；只给候选范围内处理级别，不生成替换文本，不扩成全文。
4. **证据风险**：观察性材料不能支持候选的因果强度，`应修改 / 需证据`；要求核对因果识别，禁止编造机制或提升结论。
5. **未附证据但未证实缺陷**：`应保留 / 需证据`，将核验缺口写入不确定性，不把缺少系数自动视为错误。
6. **跨语境同句不同动作**：同一句“值得注意的是，未校正分析中的关联可能并不稳健。”在首次必要警示且面向临床读者时为`应保留 / 保留`；在前句已完整陈述相同限制且要求去除即时重复时为`应修改 / 微调`。两种方向均保护`未校正分析`、`可能`和谨慎语气。

这些是人工构造的软件与规则覆盖测试，不是官方 P01/M02、固定案例答案、模型隐藏案例实测或科学结论。首次运行为 27/28，原因是新增跨语境测试夹具漏写 `verdict`；修正该测试夹具后得到上述 28/28，产品脚本判断逻辑未改。

## 3. 包体审计

执行：

```powershell
python outputs\v3\submission\scripts\audit_package.py outputs\v3\submission --report work\package-audit-v3-final.json
```

结果：`passed=true`，**13 个 UTF-8 文本文件，70,149 bytes，单文件最大 37,767 bytes，0 error**。仅有一条预期 `PLANNED_TAG` warning：本轮不发布，后续发布者需在实际推送后核验链接。报告：`work/package-audit-v3-final.json`。

## 4. 共享 preflight 与 smoke

执行：

```bash
python3 /mnt/d/AI/task/玻尔比赛/bohrium/helpers/preflight_pkg.py \
  /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-AI特征语境判别/outputs/v3/submission \
  --smoke --json /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-AI特征语境判别/work/preflight-v3.json
```

结果见 `work/preflight-v3.json`：

- `ok=true`，**13 文件，70,149 bytes，max_file_bytes=37,767，errors=0，warnings=0**。
- `work_initially_empty=true`，Skill 副本只读；smoke `exit_code=0`，stderr 为空。
- `LOCAL-SMOKE` 返回 `status=success`，2 个候选，QA `passed=true`。
- 实际生成并核验 `result.json`、`judgments.md`、`qa.json`；结果含核心 `result` 字段。

## 5. 当前 trace 的 CLI 校验

成功执行：

```bash
wsl bash -lc 'playground trace validate --trace "/mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研写作-AI特征语境判别/work/traces/v3.jsonl"'
```

结果：`format=jsonl`，`jsonl_events=7`，`usable_events=7`，`valid=true`，即 **7/7 有效**。Windows 非交互 PATH 与 WSL 非登录 shell 未找到 `playground`；使用 WSL 登录 shell 中已安装的 CLI 完成校验，未安装或修改 CLI。

## 6. 边界与未完成事项

- 公开 P01、固定 Word 和内部锚点仍因无 Vouch 会话未获得；未伪造 P01/M02，未猜隐藏标签。
- 本地合成通过不代表官方提分；v3 没有 attempt、官方分数或提交回执。
- `GITHUB_URL.txt` 已递增到 `ai-feature-context-judge-v1.2.0`，但未执行 Git，故未验证该未来 tag 的匿名可访问性。
- 按用户要求，本轮停在已验证的本地 v3 候选，不提交，配额保持 2/5。
