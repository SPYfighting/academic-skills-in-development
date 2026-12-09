# 首次基线验证记录

主流程于 2026-12-09 复跑：

```bash
python3 -B outputs/submission/tests/test_pipeline.py
python3 -B outputs/submission/scripts/validate_submission.py outputs/submission
```

结果：3 项单元/端到端测试通过；21 个 UTF-8 文本文件、102,017 bytes、0 静态错误。补齐公开评审文档后文件数增加，但执行代码未改。

合成案例覆盖：精确重复删除 1 行；同键冲突两行保留；`1.2 mmol/L → 21.6 mg/dL`；sentinel、QC 非法值、未知单位与非法数值均不填补；真值 0 保留；未审核模板拒绝执行；重复运行产物字节一致。该案例是接口与规则测试，不是平台正式答案。

边界：首版直接执行 CSV/TSV；PDF/Office 需真实提取与核对；未运行固定三案或基础 Agent 对照，未声称 Harbor 分数。
