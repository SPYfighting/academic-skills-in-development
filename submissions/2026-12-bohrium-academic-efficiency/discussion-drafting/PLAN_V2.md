# v2 优化方案与假设卡

日期：2026-12-09。状态：第二次提交候选，仅本地制备与验证；未提交平台，未执行任何 git 操作。

## 1. v1 基线与反馈边界

- 基线包：`outputs/submission/`；Skill/config/run record 版本 `1.0.0`。
- 首次 attempt：`152495`，67/100；发布提交 `0879f77b362ee41437740626076ac3015f8f3cb2`。
- v1 核心脚本 SHA-256（首次验证记录）：`3e5460425985952d650e9a8d9b1fda8de4374f10bfe1009cddd9b0ede51db747`。
- Harbor 只返回通用摘要：`Received and graded in full. Solid — refine for a more complete and rigorous solution.`。没有分项、逐案输出或失败原因，因此不把 67 分归因于任何未提供的评分细节。
- 只读查询了公开 attempts 列表和最高分公开 attempt 146381（76.6667）的元数据；其公开摘要同样是通用文本。未获得可审计的公开提交包或非空轨迹（`GET /api/attempts/146381/trace` 返回空数组），没有复制任何代码，也没有请求或重试 Vouch。v2 因此只依据本地可复现代码缺口，不依据高分方案猜测。

## 2. 审计发现的具体缺口

题面明确将公共输出要求放在 `environment/common/`，但 v1 `discover` 在 case 内没有 `output_contract` 时，无条件把“没有 inline output_contract”加入 `discovery_warnings`。`check` 又把所有 `discovery_warnings` 合并进 `uncertainties`，所以即使模型已经读取并遵守真实存在的 `common/output-requirements.md`、正文和证据都完整，最终仍会被标为 `status=partial`。

这是可由同一输入在 v1/v2 间直接复现的交付状态错误，不是从分数反推的结论。固定 C01—C03 的公共输出文档正位于 common 的事实由题面给出；具体案例 JSON 不可见，因此本地用公共文档存在/缺失两类合成布局检验，不声称已运行官方案例。

## 3. 唯一改动变量

**真实 output_contract 来源的状态归属：把已发现的公共 `common/output-requirements.md` 作为有效契约文档，而不是未解决不确定性。**

实现只改变契约发现/状态语义：

1. 从已读取的 `task_files` 记录 `output_contract_documentation`；
2. 有公共输出文档时写入信息性 `discovery_notes`，不再写入 `discovery_warnings`；
3. 最终 `result.result` 回写公共契约文档路径，供 M02 回查；
4. 若结构化契约和公共输出文档都不存在，仍保留 warning 与 `partial`，不放宽失败路径。

正文起草规则、来源三层分类、证据登记、词汇扫描、字数算法、必需产物集合、模型工作流和采样均未改变。版本号、URL、说明与测试记录只用于同步这一改动。

## 4. 对应评分点与可检验预期

- 直接对应 R4“文章可用性与交付”以及 S 中任务流程、复现记录对实际交付状态的核对；可能改善固定 C01—C03 在 common 契约布局下的真实状态记录。
- **不假设分数增量。** 可检验预期是：对无 inline contract、但存在公共 `output-requirements.md` 的同一中英输入，v1 可复现 `partial`，v2 在其余检查相同且通过时为 `success`；两版正文与 evidence 完全一致。
- inline/JSON 契约的原有成功路径应保持成功；缺材料、坏 JSON、伪造引文、超长正文等原有失败路径不得被放宽；两种契约来源都缺失时 v2 仍应为 `partial`。
- 该修改针对状态准确性，不声称提高 R1—R3 的科学内容质量，也不声称解决 900 秒模型预算问题。

## 5. 验证方案

从题目根目录执行，所有生成正文只保存在 `work/v2-tests/`：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v1
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_suite.py v2
PYTHONDONTWRITEBYTECODE=1 python3 work/v2-tests/run_contract_ab.py
PYTHONDONTWRITEBYTECODE=1 python3 outputs/v2/submission/scripts/discussion_tool.py package-check --root outputs/v2/submission
```

- `run_suite.py` 原样加载 v1 的 `work/tests/run_representative_tests.py`，分别对 v1、v2 运行全部 13 条命令和 6 组断言，覆盖中英完整流程、确定性、超长、坏 JSON、非逐字引文。
- `run_contract_ab.py` 对中英合成材料执行 v1/v2 同输入 A/B，并增加公共契约也缺失的故障路径；记录命令、退出码、stdout/stderr、耗时和结构化断言。
- 包审计另用独立系统/Python 检查核对 UTF-8、文件数、总/单文件大小、符号链接、二进制扩展、NUL、凭证形态、正式答案/运行产物不在包内，并生成逐文件 SHA-256 清单。

## 6. 风险与解释边界

- 公共文档虽然被发现，模型仍须实际阅读并满足其文字要求；`success` 只表示无结构错误和未解决不确定性，不证明科学正确。
- v2 只按精确文件名 `output-requirements.md` 识别公共文档，这是本题明示的布局；其他名称仍需要结构化契约或模型显式处理，不扩展为猜测任意 Markdown。
- 本地无法获得固定 C01—C03、官方 DeepSeek Harness 或评分分项，不能承诺官方复现或提分。
- v2 指定的 GitHub tag/目录只能写入候选包；禁止 git/push，因此远程是否已公开存在需要在获授权的发布阶段另行验证。

## 7. 回滚到 v1 的条件

出现以下任一情况，第二次候选不提交，回滚到 `outputs/submission/` 的 v1：

1. 原 v1 全套回归在 v2 上任何一项失败；
2. 同一公共契约输入下 v2 没有从 v1 的可复现 `partial` 修正为 `success`，或正文/evidence 发生非预期差异；
3. 两种契约来源都缺失时 warning/`partial` 被错误消除，或任一原有失败路径被静默通过；
4. 包类型、UTF-8、数量、大小、符号链接或凭证审计失败；
5. 官方固定案例上若可观察到该改动造成更差的实际交付/状态记录，则保留 v1，不用追加其他维度改动掩盖回退。
