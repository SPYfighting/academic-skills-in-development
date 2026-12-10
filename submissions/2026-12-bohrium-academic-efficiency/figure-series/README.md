# Figure series — challenge-c6011c12

- ARMI：`ARMI:2612.000021v1`
- Route：Harbor external verifier via `playground submit`
- Skill：`skills/consistent-scientific-figure-series/`
- Version：1.0.0；immutable tag `figure-series-v1.0.0`
- Baseline：素材映射、样式令牌、内容冻结、实际模型调用、SVG/PNG 与配置契约 QA
- Validation：3 图合成系列 100 项正向检查及 8 类故障注入通过；自测不调用生图模型
- Public-data limitation：固定案例包因当前会话无 Vouch 凭据未获得，未声称真实生图或官方案例结果
- First attempt：`152500`，job `122750`，**64.75/100**，scored / partial；Harbor reward 0.6475
- Second submission：attempt `153161`，job `123404`，tag `figure-series-v2.0.0`；逐图原子检查点与完整真实运行完成门得分 **64.0/100**，较 v1 回退 0.75，v1 64.75 保持冠军；bundle SHA-256 `04d0a8cf068ec4165109ff8d1389f617ce719c964a873ea99b0ccd5d3206c612`。
- Third submission：attempt `153816`，job `124056`，tag `figure-series-v3.0.0`；从 v1 回滚，仅增加源 SVG 保留式样式白名单编辑与审计；文本/节点/边/ID/几何保持不变。当前 submitted / evaluating，配额 3/5；bundle SHA-256 `aa2f87ae7617efe276459401a292d26c35763190d5ed3c3251f147057660e2eb`。本地 `model_calls=0`，真实生图质量未验证。
- Quota：1/5；后续 4 次保留给评分反馈后的串行迭代
- Bundle SHA-256：`331d06fe399832ccd436143c0066b01037ad891245864065b8a02a8f99149059`
