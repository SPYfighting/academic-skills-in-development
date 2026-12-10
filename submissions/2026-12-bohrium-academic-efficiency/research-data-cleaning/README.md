# Research data cleaning — challenge-a0e888fa

- ARMI：`ARMI:2611.000143v1`
- Route：Harbor external verifier via `playground submit`
- Skill：`skills/evidence-preserving-data-cleaning/`
- Version：1.0.0；immutable tag `research-cleaning-v1.0.0`
- Baseline：审核工单、显式字典/QC 规则、不填补缺失无效值、行谱系与输出回算报告
- Validation：3 项端到端测试和静态包校验通过；11→10 行合成故障案例与 7 项 QA 符合预期
- Public-data limitation：公开下载仅含元数据，未声称正式三案结果
- First attempt：`152497`，job `122747`，**71.0/100**，scored / partial；Harbor reward 0.71
- Second submission：attempt `152664`，job `122906`，tag `research-cleaning-v2.0.0`；显式 workorder 机械适配与 fail-closed 预检得分 **69.6667/100**，较 v1 回退 1.3333；该假设归档，v1 仍为冠军。bundle SHA-256 `bf93ab69ae89211fbf0b18fb7c0bbe443152311df3823647efed5d658b56c213`。
- Third submission：attempt `153158`，job `123401`，tag `research-cleaning-v3.0.0`；回到 v1，只增加事后非阻断 `delivery_audit.json`；v1 的 10 个既有输出文件与 v3 哈希完全一致。得分 **71.3333/100**，较 v1 +0.3333，成为新冠军；配额 3/5。bundle SHA-256 `945bc096a46ecff6a9219f4717b84fafcf47bb9326bb173003fef726e3d00637`。
- Fourth submission：attempt `153814`，job `124054`，tag `research-cleaning-v4.0.0`；仅修复早期异常结果的 `status=error` 与契约结构保留，合法运行的 11 个输出与 v3 完全同哈希。当前 submitted / evaluating，配额 4/5；bundle SHA-256 `d9f41ed7058df6ca59803eb04ceb0789d77fe848cb9de160bd6aa1965272ba46`。
- Quota：1/5；后续 4 次保留给评分反馈后的串行迭代
- Bundle SHA-256：`853f2e24c5ec1a4b59f54e2ae896ff0fa3f0cb28c7edc8fe172b7549539ee421`
