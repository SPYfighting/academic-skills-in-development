# QA checklist

Runner 自动检查，Agent 在交付前阅读 `qa.json`：

- [ ] `case_id` 存在。
- [ ] `output_contract` 每个字段非 null；无法填充时 status=partial。
- [ ] `contract_report.json` 中显式要求的图型、单位、误差与显著性均已覆盖。
- [ ] `figure_contract.json` 有核心问题、面板证据、目标宽度与审稿风险；面板覆盖所有图且无重复签名。
- [ ] 多面板复合图使用 A/B/C 标签，PDF 物理宽度为目标 89/183 mm，PNG 为 300 dpi。
- [ ] `visual_qa/page-1.png` 已由 Agent 实际查看；无法查看时明确写 not performed。
- [ ] `raw/manifest.json` 存在且快照哈希一致；大文件跳过有原因。
- [ ] palette 对比度与灰度筛查已读；低对比度或低灰度差异有冗余编码。
- [ ] Agent 显式 plan 与任务契约冲突时，QA 如实报告，不静默覆盖。
- [ ] 至少一张图；每图有 caption、source、statistics、changes。
- [ ] 源文件 SHA-256 与发现阶段一致。
- [ ] 从源数据重新执行清洗与统计，行数、均值、n、误差与图表 CSV 一致。
- [ ] SVG 含 live `<text>`，不是轮廓字或截图。
- [ ] PDF 存在且可读；`pdffonts` 可用时确认 emb=yes。
- [ ] PNG 存在、非空、300 dpi、宽度足够单栏打印。
- [ ] 柱图/计数图零基线；对数轴数据全正。
- [ ] 没有饼图；无序分类没有折线。
- [ ] 单位、图例、n、误差定义、统计方法与限制写清。
- [ ] `code/`、`environment.json`、`run.log` 存在。
- [ ] 所有缺失、重复、过滤、类型转换、异常值处理有记录。
- [ ] 未编造隐藏案例、白板、分数或软件状态。
