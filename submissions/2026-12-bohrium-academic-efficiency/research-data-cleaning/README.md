# Research data cleaning — challenge-a0e888fa

- ARMI：`ARMI:2611.000143v1`
- Route：Harbor external verifier via `playground submit`
- Skill：`skills/evidence-preserving-data-cleaning/`
- Version：1.0.0；immutable tag `research-cleaning-v1.0.0`
- Baseline：审核工单、显式字典/QC 规则、不填补缺失无效值、行谱系与输出回算报告
- Validation：3 项端到端测试和静态包校验通过；11→10 行合成故障案例与 7 项 QA 符合预期
- Public-data limitation：公开下载仅含元数据，未声称正式三案结果
- First attempt：`152497`，job `122747`，**71.0/100**，scored / partial；Harbor reward 0.71
- Second submission：attempt `152664`，job `122906`，tag `research-cleaning-v2.0.0`；仅增加显式 workorder 机械适配与 fail-closed 预检；3+6 项测试通过。当前 submitted / queued，bundle SHA-256 `bf93ab69ae89211fbf0b18fb7c0bbe443152311df3823647efed5d658b56c213`。
- Quota：1/5；后续 4 次保留给评分反馈后的串行迭代
- Bundle SHA-256：`853f2e24c5ec1a4b59f54e2ae896ff0fa3f0cb28c7edc8fe172b7549539ee421`
