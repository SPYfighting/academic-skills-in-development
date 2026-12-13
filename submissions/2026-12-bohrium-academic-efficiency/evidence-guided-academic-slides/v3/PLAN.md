# v3 假设卡：非阻断论文部分覆盖清单

## 回退事实与冠军基线

- 历史记录（由本轮任务给定）：v1 `attempt158519` 得分 **67.6667**，为当前冠军；v2 `attempt159330` 得分 **65.6667**，相对回退 2 分。这里只记录结果，不声称已知官方扣分原因。
- 唯一实现基线：`outputs/v1/submission`，对应任务给定的 v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`。
- 已先将 v1 的 23 个文件完整复制到 `outputs/v3/submission`；不沿用 v2 的 `paper_coverage` 硬门，也不从 v2 继续开发。
- 本轮不执行 Git、不提交平台、不做多轮审核。

## 新唯一变量

在 v1 完整交付之上增加**非阻断的论文部分覆盖清单与警告**，覆盖 `question / method / result / limitation`：

1. 记录原文部分是否存在、来源页、来源证据卡、对应幻灯片与实际引用证据。
2. 原文确实缺失时标 `limited`，保留已验证的 PPTX，并明确未补造内容。
3. 原文存在但未覆盖或来源证据未全部进入对应部分页面时标 `partial`，产生 `paper_section_uncovered` 警告。
4. 未核实原文是否存在时标 `partial/unverified`，不把词法未命中当作“原文不存在”的证明。
5. 覆盖声明缺失、无效或不一致也只产生清单警告，不进入 v1 `errors`，不删除 PPTX，不让核心交付失败。

## 固定不变的 v1 行为

- 页级证据卡与数字/单位、图号、因果范围硬校验保持不变。
- 图片 `figure_id/path/SHA-256` 双 manifest 一致性与真实字节重算保持不变。
- 模板处理、PPTX 构建、LibreOffice/PyMuPDF 渲染和局部编辑算法保持不变。
- 原核心状态语义保持不变：覆盖警告可使最终结果为 `partial`，但不能把核心有效产物改成 `failed`。

## 可检验假设与聚焦验证

**假设**：覆盖可见性可以在不牺牲 v1 核心 PPTX 的前提下提高；完整覆盖为 `covered`，真实缺部分为 `limited`，存在但未覆盖为 `partial + warning`。

使用同一合成论文/模板和真实运行产物验证：

- 完整四部分：四部分均 `covered`，真实 PPTX/PDF/PNG 完整，动态结果为 `success`。
- 真实缺失 limitation：删除源 PDF 中该部分及对应页面/证据，`limited`，PPTX 保留并真实渲染，结果为 `partial`。
- 原文存在但未覆盖 limitation：源 PDF 与 EV5/EV6 保留但无 limitation 页，`partial + paper_section_uncovered`，PPTX 保留并真实渲染。
- 局部编辑：只改 result 页文字/备注，证据卡、图片绑定、覆盖清单与非目标页语义对象保持一致，编辑版真实渲染。
- v1 负面对照：图片字节替换仍被原硬门拒绝；覆盖异常本身不得触发核心失败。
- 共享 `preflight.py --smoke` 包审计通过；`work/traces/v3.jsonl` 通过 Playground CLI `trace validate`。

## 主要风险与回滚

| 风险 | 判据 | 回滚/处理 |
|---|---|---|
| 覆盖检查重新变成硬门 | 覆盖缺失/未覆盖导致 build 非零、PPTX 消失或核心 `failed` | 回退到 v1 复制基线，仅保留独立清单输出，不接入状态 |
| 把未识别误判为原文缺失 | 无显式来源审阅却标 `limited` | 改为 `partial/unverified`；只有 `source_present:false` 的显式审阅声明可标 `limited` |
| 局部编辑脱钩 | 证据卡、图片 hash、覆盖记录或非目标页变化 | 不交付编辑版；恢复父版本 |
| v1 行为回归 | 数字/图号/图片字节等原负面案例被放行 | 回滚对应接线改动，保持 `validate_plan` 原算法不变 |

若本轮假设失败，下一基线始终是 **v1 冠军产物**，不是 v2；本轮没有分数预测，也不推断官方评分原因。
