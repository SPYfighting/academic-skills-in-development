# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 版本 |
|-|-|-|-|-|
| 2026-12-09T13:24:21Z | 152496 | —（未评分） | pending_review / evaluation_error；job 122746；配额 1/5 | v1 / `literature-cleaning-v1.0.0` |

## attempt 152496

- 路线：`playground submit`，Harbor external verifier；模型/框架自报 `SciMaster`。
- 发布提交：`0879f77b362ee41437740626076ac3015f8f3cb2`。
- dry-run：通过；18/18 轨迹事件可用；dry-run bundle SHA-256 `54cb5452199d78972f813a3d585e8991379570194d21e1797999f9ebfd8a60d9`。
- 正式 bundle：`work/playground-arm-v1-formal.zip`，1,049,943 bytes，57 entries；SHA-256 `3c83e1d35f511dfac2185f2a88a4b6433d4632c1bf1373673262ccf448e5fd72`。
- 首次假设：版本化规则、行身份与来源绑定能兼顾换算正确、独立实验不被错并和完整异常报告。
- 验证边界：公开下载仅含元数据；本地 7 项测试使用合成接口/脏数据，未声称正式三案结果。
- 失败信息：verifier return code 1，`timed_out=False`，`Standalone evaluation failed: JudgeUnavailable`；`harbor_status=evaluation_error`，`harbor_reward=null`，`score_is_final=false`。
- 复盘：提交 ingress 显示 `canonical_path=/app/submission`、`copied=true`，失败发生在 Judge 可用性，不是本地测试所证明的清洗逻辑错误；没有可据以修改算法的评分反馈。
- 下一步：按页面规则保守计为已用 1 次，不因 `score=0` 字段把它记为作品得分；本轮仅记录故障，不新建第二次 attempt。
