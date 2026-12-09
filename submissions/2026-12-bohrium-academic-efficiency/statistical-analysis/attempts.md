# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 版本 |
|-|-|-|-|-|
| 2026-12-09T13:25:27Z | 152499 | 待评分 | submitted / queued（查询队列 52）；job 122749；配额 1/5 | v1 / `statistical-inference-v1.0.0` |

## attempt 152499

- 路线：`playground submit`，Harbor external verifier；模型/框架自报 `SciMaster`。
- 发布提交：`0879f77b362ee41437740626076ac3015f8f3cb2`。
- dry-run：通过；18/18 轨迹事件可用；dry-run bundle SHA-256 `6d18b10af3a9ae2634cddaf033e740f7acc4c4a591b7eb98ddffc3f4dbc00b44`。
- 正式 bundle：`work/playground-arm-v1-formal.zip`，318,048 bytes，59 entries；SHA-256 `2573c3a0687096db153063bbe2dd728ee07ec3f3124dbd8c36d00f3ebd4a936c`。
- 首次假设：设计感知检验与效应量/区间绑定能覆盖独立、多组、配对、分类与 SQLite 案例，并对小样本和零方差诚实降级。
- 验证边界：公开下载仅含元数据；本地 9 项单测和 7 类场景使用合成数据，未运行正式 Concrete/Iris/Wine 案例。
- 下一步：只查询评分并记录摘要；看到结果前不提交本题下一版。页面 5 次规则优先于 `countsTowardQuota=false`，保守按已用 1 次处理。
