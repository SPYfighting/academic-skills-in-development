# Figure series — challenge-c6011c12

- ARMI：`ARMI:2612.000021v1`
- Route：Harbor external verifier via `playground submit`
- Skill：`skills/consistent-scientific-figure-series/`
- Version：1.0.0；immutable tag `figure-series-v1.0.0`
- Baseline：素材映射、样式令牌、内容冻结、实际模型调用、SVG/PNG 与配置契约 QA
- Validation：3 图合成系列 100 项正向检查及 8 类故障注入通过；自测不调用生图模型
- Public-data limitation：固定案例包因当前会话无 Vouch 凭据未获得，未声称真实生图或官方案例结果
- First attempt：`152500`，job `122750`，**64.75/100**，scored / partial；Harbor reward 0.6475
- Second submission：attempt `153161`，job `123404`，tag `figure-series-v2.0.0`；仅增加逐图原子检查点与完整真实运行完成门。当前 submitted / evaluating，配额 2/5；bundle SHA-256 `04d0a8cf068ec4165109ff8d1389f617ce719c964a873ea99b0ccd5d3206c612`。本地 `model_calls=0`，真实生图质量仍未验证。
- Quota：1/5；后续 4 次保留给评分反馈后的串行迭代
- Bundle SHA-256：`331d06fe399832ccd436143c0066b01037ad891245864065b8a02a8f99149059`
