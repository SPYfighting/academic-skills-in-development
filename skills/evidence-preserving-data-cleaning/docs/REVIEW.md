# 评审说明

- 题目：`challenge-a0e888fa` / `ARMI:2611.000143v1`。
- 方法：只执行经审核的数据字典、per-metric unit/QC rules 与 cleaning workorder；未审核模板拒绝运行。
- 评分对应：正确性由显式映射、Decimal 换算和冲突保留支撑；完整性由清洗表、行谱系、变更台账、复核与回算质量报告支撑；可靠性由故障路径和确定性测试支撑。
- 实测：主流程复跑 3 项端到端测试及包校验通过；精确重复删除、同键冲突保留、单位换算、sentinel/QC/未知单位不填补和真值 0 保留均符合预期。
- 边界：首版直接执行 CSV/TSV；PDF/Office 需先真实提取并核对。结构 QA 不替代科学裁决，未声称正式案例成绩。
- 首次提交：v1 调研后基线；公开版本 tag `research-cleaning-v1.0.0`。

![方法流程](example.svg)
