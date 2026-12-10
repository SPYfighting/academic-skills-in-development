# Statistical analysis — challenge-c0e1e220

- ARMI：`ARMI:2611.000144v1`
- Route：Harbor external verifier via `playground submit`
- Skill：`skills/design-aware-statistical-analysis/`
- Version：1.0.0；immutable tag `statistical-inference-v1.0.0`
- Baseline：设计感知统计计划、估计/效应量/区间、诊断、多重比较、独立数值 QA 与审慎解释
- Validation：9 项单测和 7 类端到端场景通过；覆盖独立、多组、配对、分类、零方差和 SQLite
- Public-data limitation：公开下载仅含元数据，未声称正式 Concrete/Iris/Wine 案例结果
- First attempt：`152499`，job `122749`，**69.3333/100**，scored / partial；Harbor reward 0.69333333
- Second submission：attempt `152665`，job `122907`，tag `statistical-inference-v2.0.0`；任务/契约预检门控得分 **70.0/100**，较 v1 +0.6667，为当前冠军；幅度接近评估波动，不声称门控已证实有效。bundle SHA-256 `e36591671a115ba881eca5864a003169636f6e76a4547a24f10f72fc4347f452`。
- Third submission：attempt `153159`，job `123402`，tag `statistical-inference-v3.0.0`；逐分析数值绑定解释卡得分 **69.6667/100**，较 v2 回退 0.3333，v2 70.0 保持冠军。bundle SHA-256 `cb52ec5c47e92492d8fc88a368c0db0d4a3482482d54e3443fe1e03c3572e1c0`。
- Fourth submission：attempt `153815`，job `124055`，tag `statistical-inference-v4.0.0`；从 v2 回滚，仅增加 completed paired-long paired-t 的独立数值 QA；15 个分析 508 项既有字段与 v2 一致。当前 submitted / queued，配额 4/5；bundle SHA-256 `beb64a33a37c55dbc9e7174d6b594c3aac6264045c4e574eaf1b8ade471036b2`。
- Quota：1/5；后续 4 次保留给评分反馈后的串行迭代
- Bundle SHA-256：`2573c3a0687096db153063bbe2dd728ee07ec3f3124dbd8c36d00f3ebd4a936c`
