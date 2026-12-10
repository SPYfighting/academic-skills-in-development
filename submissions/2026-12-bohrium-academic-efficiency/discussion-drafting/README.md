# Discussion drafting — challenge-b54a152b

- ARMI：`ARMI:2612.000033v1`
- Route：Harbor external verifier via `playground submit`
- Skill：`skills/evidence-bound-discussion/`
- Version：1.0.0；immutable tag `discussion-drafting-v1.0.0`
- Baseline：来源三层分流、完整讨论起草、逐主张证据绑定、防御表达语义复核与契约检查
- Validation：13 个命令、6 组断言；中英合成案例与失败路径通过，详见 `VALIDATION.md`
- Public-data limitation：固定案例包因当前会话无 Vouch 凭据未获得，未声称官方三案结果
- First attempt：`152495`，job `122745`，**67.0/100**，scored / partial；Harbor reward 0.67
- Second submission：attempt `152662`，job `122904`，tag `discussion-drafting-v2.0.0`；公共契约状态修复，得分 **72.6667/100**，较 v1 +5.6667，为当前冠军；bundle SHA-256 `012382d6a85f19ff67628f9183373c2ae54d607223b486fd0266b944582406bc`。
- Third submission：attempt `153155`，job `123398`，tag `discussion-drafting-v3.0.0`；仅补全契约必需产物在 `result.artifacts` 中的登记，正文/证据不变。得分 **74.0/100**，较 v2 +1.3333，成为新冠军；配额 3/5。bundle SHA-256 `c6f7e291e1e6aef1020cd814a2830fbd73d62f71c8f7e574ba805907cebf3fc9`。
- Fourth submission：attempt `153813`，job `124053`，tag `discussion-drafting-v4.0.0`；仅检查 `required_result_fields` 的最终存在性，字段缺失 failed、存在时科学文本与 v3 一致。当前 submitted / evaluating，配额 4/5；bundle SHA-256 `dd13a0af78265f3363e45259966148122aaafc3b137afbd4a75139024c835731`。
- Quota：1/5；后续 4 次保留给评分反馈后的串行迭代
- Bundle SHA-256：`d82896916211a167d7f47a059b4bb689670f5b388487085269a7a2645ba1c90c`
