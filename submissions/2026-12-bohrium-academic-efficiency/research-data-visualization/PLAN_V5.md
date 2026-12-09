# v5 收尾方案与假设卡（第 5 次、最后一次提交候选）

## 边界与基线

- 本轮只准备本地候选；**禁止平台提交、禁止 git 操作、禁止修改其他题目**。
- 历史分数：v1=68.3333，v2=68.3333，v3=71.0（冠军，Skill commit `af05f093fb7533f57546d5b2d5cb45405969ea09`），v4=67.6667（相对冠军 -3.3333，回退）。
- 严格从 `outputs_v3/submission/` 复制到 `outputs_v5/submission/`；不继承 v4 的显式计数/频数选型改动，不覆盖 v1–v4。
- 最后一次不做新图型、统计、规划或规划器功能；文档与版本元数据更新不构成第二个功能变量。

## 审计发现与冠军复现

v3 的 `SKILL.md` 要求所有任务查看 `/app/output/visual_qa/page-1.png`，`README.md` 也承诺 rendered visual-QA page；但实现只在 `render_composite()` 的多面板分支生成该产物。单图任务的 SVG/PDF/PNG 可以成功，`result.outputs.visual_qa` 和 `visual_qa/page-1.png` 却缺失，且 QA 不检查这个文档化交付项。

冠军原始代码复现：

```bash
PATH="/opt/homebrew/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 \
  /Users/hy/miniforge3/bin/python3 outputs_v3/submission/scripts/run.py all \
  --input "$PWD/outputs_v3/submission/examples/contract_case" \
  --work "$PWD/work/v5-repro-v3-poppler/work" \
  --output "$PWD/work/v5-repro-v3-poppler/output"
```

结果：exit 0、status=success、QA 24/24，但输出树没有 `visual_qa/`，`result.outputs` 没有 `visual_qa`。证据保存在 `work/v5-repro-v3-poppler/`。

## 唯一改动与可检验假设

**唯一功能变量：补齐单图最终导出件的 rendered visual-QA 交付链。**

1. `charting.py` 新增单图视觉 QA 导出 helper：优先从最终 PDF 用 `pdftoppm` 生成 `visual_qa/page-1.png`；工具不可用时复制最终 300 dpi PNG，并在 JSON 中如实记录 `method`。
2. `run.py` 仅在 `not compose and charts` 的单图成功分支调用 helper，把 `visual_qa.json` 写入 `result.outputs` 与 artifacts；失败写入 warnings/uncertainties，不伪造成功。
3. `qa.py` 对有图结果统一检查 visual-QA JSON 与 page PNG 是否存在；多面板沿用原路径，无数据仍按原契约 partial。

假设：该修复提高单图任务的交付一致性、导出可核验性与可靠体验，不改变任何图型选择、统计数值、清洗规则、计划解析或既有画面。它是本地完整性假设，**不预测 Harbor 分数**。

## 对应评分点

- 实际效果：单图也具备文档承诺的最终渲染检查页与完整 result 路径。
- 可靠体验：缺失交付项成为 required QA；渲染工具缺失有明确降级方法。
- 使用增益：无需 Agent 自行补导单图检查页。
- 生态贡献：单图与多面板遵循同一视觉验收契约。

## 验证方案与结果

- 同一单图契约案例：v3 24/24 但无 visual QA；v5 25/25，新增 `rendered_visual_qa_present`，方法 `pdftoppm-150dpi`。
- 无 `pdftoppm` 的隔离 PATH：v5 25/25，`method=png-copy-300dpi`，页面存在。
- v3 完整回归在 `work/v5-regression/` 隔离运行：中文长表、Iris、Wine SQLite、宽表、Excel/JSON、契约、双面板、显著性、损坏 plan、无数据，以及契约覆盖与两个随包示例，共 13/13 符合预期。
- 真实查看：单图、中文、Iris、Wine、双面板 `page-1.png`；未见遮挡、截断或空白图。
- 单变量对照：v3/v5 的 `plan.resolved.json` 与 `figure_data.csv` 完全一致，单图 SVG/PNG SHA-256 分别一致；PDF 物理尺寸和字体 QA 均通过。PDF 文件哈希因生成元数据时间不同而不同，不把二进制哈希相同作为要求。
- 完整证据见 `work/v5-验证记录.md`。

## 风险与限制

- PNG copy 降级不是独立 PDF 栅格化；JSON 的 `method` 明确区分，不能把它描述成 PDF 渲染成功。
- `visual_qa.json` 保持 `rendered_pending_agent_review`；程序化检查通过不等于人工视觉通过，实际查看仅针对本地关键案例。
- 未修复也不扩展其他异常分支，例如多图计划只剩一个成功面板时的主图回退；避免引入第二个变量。
- `GITHUB_URL.txt` 第一行按要求指向 `research-data-visualization-v5.0.0` 分支；本轮禁止 git/推送，因此不声称分支已公开或链接已验证 HTTP 200。
- 本地完整回归不等于隐藏案例或平台得分保证。

## 失败不再提交的边界

这是第 5 次也是最后一次候选。若任一既有回归出现非预期退化、针对性导出测试失败、关键图真实查看发现新增缺陷，或提交包审计不满足 UTF-8 文本/≤50 文件/单文件≤500KB/总≤2MB/无符号链接/无二进制/无凭证，则将 v5 标为 **not ready**，**不再提交，也不再用新功能或第 6 次尝试补救**。v3 71.0 保持冠军记录；v4 不回接。候选通过只表示具备交付条件，平台提交由协调方在授权边界外另行决定，本轮不执行。
