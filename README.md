# Academic Skills in Development

比赛期间开发中的学术技能与提交产物。稳定版技能仍放在 [my-academic-skills](https://github.com/SPYfighting/my-academic-skills)；本仓库只放比赛版本、衍生版本和对应提交记录。

## 比赛作品：科研数据可视化

Bohrium Playground `challenge-9562cc8d`（12 月赛 · analysis）。

- 技能：[research-data-visualization](skills/research-data-visualization/)
- 基线：确定性数据发现、选图、统计、SVG/PDF/PNG 导出、回算 QA 与契约字段填充
- 本地验收：Iris CSV、Wine SQLite、中文长表与宽表时间序列
- 提交记录：[submissions/2026-12-bohrium-academic-efficiency/research-data-visualization/](submissions/2026-12-bohrium-academic-efficiency/research-data-visualization/)
- 状态：v1/v2 均 **68.33**；v3 attempt `151084` 已提交，Harbor 评分中
- 评审说明：[docs/research-data-visualization.md](docs/research-data-visualization.md)

![科研数据可视化合成示例](docs/research-data-visualization-bar.png)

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
| [research-data-visualization](skills/research-data-visualization/) | 从真实表结构生成可追溯科研统计图，含清洗、统计、图注、SVG/PDF/PNG 与回算 QA | v1/v2 68.33；v3 attempt `151084` 评分中 |
| [source-bound-schematic](skills/source-bound-schematic/) | 从材料抽取实体/关系/数据，生成或编辑可追溯的科研示意图（SVG/PDF/PNG），带证据表与导出检查 | v3 最佳 69/100；v5 为最新功能版 |

## 技能来源

- 新写的比赛技能直接放在 `skills/`。
- 从 [my-academic-skills](https://github.com/SPYfighting/my-academic-skills) 衍生的版本，必须在技能目录的 `NOTICE.md` 写明来源、原路径、许可证和改动范围。
- 原仓库只读参考，不在本仓库内修改它。

## 使用

技能遵循 Agent Skills 约定：每个目录一个 `SKILL.md`，带合法的 `name` 与 `description` frontmatter。Codex 可把技能目录放到 `~/.codex/skills/`，或直接引用仓库内的路径。

## 许可

本仓库代码采用 MIT 许可证。第三方材料沿用各自许可证，并在对应技能的 `NOTICE.md` 中注明。
