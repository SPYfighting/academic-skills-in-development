# 提交记录

| 时间（UTC） | attempt id | 分数 | 状态 | 版本 |
|-|-|-|-|-|
| 2026-12-09T13:26:01Z | 152500 | 64.75/100 | scored / partial；`trace_factor=1`；job 122750；配额 1/5，剩 4 次 | v1 / `figure-series-v1.0.0` |
| 2026-12-10T02:46:03Z | 153161 | 待评分 | submitted / evaluating；job 123404；配额 2/5，剩 3 次 | v2 / `figure-series-v2.0.0` |

## attempt 152500

- 路线：`playground submit`，Harbor external verifier；模型/框架自报 `SciMaster`。
- 发布提交：`0879f77b362ee41437740626076ac3015f8f3cb2`。
- dry-run：通过；18/18 轨迹事件可用；dry-run bundle SHA-256 `d323edb470d3303a5fbf0e9eaae238a418567e07bf617b74eaed5e66d0ef9036`。
- 正式 bundle：`work/playground-arm-v1-formal.zip`，274,650 bytes，83 entries；SHA-256 `331d06fe399832ccd436143c0066b01037ad891245864065b8a02a8f99149059`。
- 首次假设：内容冻结、资产映射和样式继承能减少对象遗漏、科学内容改变与系列间风格漂移；真实运行必须实际调用生图模型。
- 验证边界：公开固定案例包因无 Vouch 凭据未获得；本地 3 图 100 项结构检查 `model_calls=0`，不声称真实生图或官方案例结果。
- 下一步：只查询评分并记录摘要；看到结果前不提交本题下一版。页面 5 次规则优先于 `countsTowardQuota=false`，保守按已用 1 次处理。
- 评分结果：64.75/100，`scored / partial`，`trace_factor=1`。摘要为 `Received and graded in full. Solid — refine for a more complete and rigorous solution.`，无分项，不能据此推断具体失分维度。

## v2 本地候选（未提交）

- 日期：2026-12-10；目录：`outputs/v2/submission/`；候选定位 tag `figure-series-v2.0.0`，未执行 git，未验证 tag 部署。
- 唯一变量：逐图原子检查点与完整真实产物/调用/视觉复核完成门；详见 `work/v2-优化方案与假设卡.md`。
- 本地验证与包审计：见 `work/v2-验证记录.md`、`work/v2-test-results/final/`。所有本地运行 `model_calls=0`，真实图像模型路径未验证。
- 发布提交：`b7719dffd52a547c599db043f69abea86207659f`；固定 tag 的作品目录、SKILL 和示例 SVG 匿名 HTTP 200；本轮轨迹 18/18 可用。
- dry-run：通过；bundle SHA-256 `28e67d6a0cf777856f3fa8d078cba6fbed92bf74e2d9c525c3c38dc2e37c6b86`，322,105 bytes。
- 正式提交：attempt `153161`，job `123404`；bundle `work/playground-arm-v2-formal.zip`，322,105 bytes，87 entries；SHA-256 `04d0a8cf068ec4165109ff8d1389f617ce719c964a873ea99b0ccd5d3206c612`。
- 状态：submitted / evaluating，配额 2/5；出分前不提交第三版。本地 `model_calls=0`、真实生图质量未验证的限制不变；若回退则保留 v1。
