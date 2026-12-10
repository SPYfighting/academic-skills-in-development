# Academic Skills in Development

比赛期间开发中的学术技能与提交产物。稳定版技能仍放在 [my-academic-skills](https://github.com/SPYfighting/my-academic-skills)；本仓库只放比赛版本、衍生版本和对应提交记录。

## 比赛作品：科研示意图生成与编辑

Bohrium Playground `challenge-98e5a474`（12 月赛 · 科研绘图）。

- 最佳提交：attempt `150305`，Harbor **69 / 100**
- 最佳技能版本：`44648ad`（v3）
- 评审说明：[docs/README.md](docs/README.md)
- 架构与设计：[docs/architecture.md](docs/architecture.md)
- 版本与分数：[CHANGELOG.md](CHANGELOG.md)
- 提交记录：[submissions/2026-12-bohrium-academic-efficiency/scientific-diagram/](submissions/2026-12-bohrium-academic-efficiency/scientific-diagram/)

![示例图](docs/example.png)

> 合成示例，不是平台正式测试案例。

题面另设 GitHub 公开作品链接附加分，最高 5 分；最终有效分是否按 69 + 5 计算，以主办方口径为准。

## 为什么单独一个仓库

- Bohrium Playground 等比赛需要可公开访问的作品链接。
- 比赛技能迭代快，需要保留每次提交对应的版本、分数和改动。
- 所有比赛产物集中在这里，不再为每道题或每场比赛新建仓库。

## 目录

```text
skills/<skill-name>/                 可复用技能：SKILL.md、scripts、references、examples
submissions/<period>/<challenge>/    每道题的提交记录：challenge id、attempt id、分数、所用 skill commit
```

## 技能

| Skill | 用途 | 状态 |
|-|-|-|
| [source-bound-schematic](skills/source-bound-schematic/) | 从材料抽取实体/关系/数据，生成或编辑可追溯的科研示意图（SVG/PDF/PNG），带证据表与导出检查 | v3 最佳 69/100；v5 为最新功能版 |
| [replayable-scientific-analysis](skills/replayable-scientific-analysis/) | 将 CSV/TSV/JSON/SQLite 推进为可复算的清洗、连接、统计、分类、作图、报告与嵌套契约回填结果 | v4 77/100（best）；v5 attempt `151575`：72/100；配额 5/5，停止迭代 |
| [evidence-bound-discussion](skills/evidence-bound-discussion/) | 仅依据研究记录起草完整讨论，分离事实、未验证问题与未来建议，逐主张绑定证据并预防冗余防御表达 | v3 attempt `153155`：74.0（冠军）；v4 attempt `153813` 待评分，tag `discussion-drafting-v4.0.0` |
| [traceable-literature-cleaning](skills/traceable-literature-cleaning/) | 文献抽取表的字段/单位标准化、行级来源溯源、上下文去重与冲突复核 | v1 attempt `152496`：JudgeUnavailable，未评分；tag `literature-cleaning-v1.0.0` |
| [evidence-preserving-data-cleaning](skills/evidence-preserving-data-cleaning/) | 按审核工单处理汇聚表转录故障，保留原值、行谱系和回算质量报告，不填补缺失或无效源值 | v3 attempt `153158`：71.3333（冠军）；v4 attempt `153814` 待评分，tag `research-cleaning-v4.0.0` |
| [design-aware-statistical-analysis](skills/design-aware-statistical-analysis/) | 按研究设计选择统计方法，交付效应量、区间、诊断、多重比较和独立数值 QA | v2 attempt `152665`：70.0（冠军）；v3 回退；v4 attempt `153815` 待评分，tag `statistical-inference-v4.0.0` |
| [research-data-visualization](skills/research-data-visualization/) | 按数据结构与分析目的生成可复算科研图，交付 SVG/PDF/PNG、数据回算与渲染后视觉 QA | v3 冠军 71.0；v5 attempt `152667`：70.0；配额 5/5，停止迭代 |
| [consistent-scientific-figure-series](skills/consistent-scientific-figure-series/) | 通过素材映射、样式令牌和内容保护完成系列图统一、新增与替换，交付 SVG/PNG 和复用配置 | v1 attempt `152500`：64.75（冠军）；v2 回退；v3 attempt `153816` 待评分，tag `figure-series-v3.0.0` |

## 技能来源

- 新写的比赛技能直接放在 `skills/`。
- 从 [my-academic-skills](https://github.com/SPYfighting/my-academic-skills) 衍生的版本，必须在技能目录的 `NOTICE.md` 写明来源、原路径、许可证和改动范围。
- 原仓库只读参考，不在本仓库内修改它。

## 使用

技能遵循 Agent Skills 约定：每个目录一个 `SKILL.md`，带合法的 `name` 与 `description` frontmatter。Codex 可把技能目录放到 `~/.codex/skills/`，或直接引用仓库内的路径。

## 许可

本仓库代码采用 MIT 许可证。第三方材料沿用各自许可证，并在对应技能的 `NOTICE.md` 中注明。
