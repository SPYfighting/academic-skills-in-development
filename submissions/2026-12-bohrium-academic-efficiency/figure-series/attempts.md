# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 版本 |
|-|-|-|-|-|
| 2026-12-09T13:26:01Z | 152500 | 待评分 | submitted / queued（查询队列 53）；job 122750；配额 1/5 | v1 / `figure-series-v1.0.0` |

## attempt 152500

- 路线：`playground submit`，Harbor external verifier；模型/框架自报 `SciMaster`。
- 发布提交：`0879f77b362ee41437740626076ac3015f8f3cb2`。
- dry-run：通过；18/18 轨迹事件可用；dry-run bundle SHA-256 `d323edb470d3303a5fbf0e9eaae238a418567e07bf617b74eaed5e66d0ef9036`。
- 正式 bundle：`work/playground-arm-v1-formal.zip`，274,650 bytes，83 entries；SHA-256 `331d06fe399832ccd436143c0066b01037ad891245864065b8a02a8f99149059`。
- 首次假设：内容冻结、资产映射和样式继承能减少对象遗漏、科学内容改变与系列间风格漂移；真实运行必须实际调用生图模型。
- 验证边界：公开固定案例包因无 Vouch 凭据未获得；本地 3 图 100 项结构检查 `model_calls=0`，不声称真实生图或官方案例结果。
- 下一步：只查询评分并记录摘要；看到结果前不提交本题下一版。页面 5 次规则优先于 `countsTowardQuota=false`，保守按已用 1 次处理。
