# research-data-visualization 版本记录

## v5.0.0 — 2026-12-09（本地最后候选，未提交）

- 基线：v3 冠军 71.0，commit `af05f093fb7533f57546d5b2d5cb45405969ea09`；v4=67.6667，回退 3.3333。
- 回滚：从 `outputs_v3/submission/` 新建 `outputs_v5/submission/`，不继承 v4 计数选型，不覆盖旧版。
- 唯一改动：单图也生成文档已有的 `visual_qa/visual_qa.json` 与 `visual_qa/page-1.png`，写入 result/artifacts，并做 required 存在性 QA；优先 PDF 渲染，缺少 `pdftoppm` 时明确记录 PNG copy 降级。
- 非目标：没有新图型、统计、清洗、规划或选型逻辑；多面板路径保持不变。
- 验证：13/13 隔离回归符合预期；单图 PDF 渲染和 PNG fallback 均 25/25；关键渲染图已实际查看；单图计划/绘图数据与 v3 一致，SVG/PNG 哈希一致。
- 边界：未平台提交、未 dry-run、未 git 操作；指定 GitHub 分支的公开可访问性未验证。失败则不再提交。

## v4 — 2026-12-09

- Attempt `151815`；计数/频数任务显式选型改动。
- 结果：67.6667/100，相对 v3 -3.3333；判定回退，不作为 v5 基线。

## v3 — 2026-12-08（冠军）

- Attempt `151084`；Skill commit `af05f093fb7533f57546d5b2d5cb45405969ea09`。
- 科学图契约、多面板、精确导出、raw snapshot、palette audit 与渲染后视觉 QA。
- 结果：71.0/100，相对 v1/v2 +2.6667。

## v2 — 2026-12-08

- Attempt `150671`；契约驱动执行与类型感知 result 映射。
- 结果：68.3333/100，delta 0.0。

## v1 — 2026-12-08

- Attempt `150524`；确定性数据发现、选图、统计、SVG/PDF/PNG 与回算 QA 基线。
- 结果：68.3333/100。
