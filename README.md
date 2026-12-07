# Academic Skills in Development

比赛期间开发中的学术技能与提交产物。稳定版技能仍放在 [my-academic-skills](https://github.com/SPYfighting/my-academic-skills)；本仓库只放比赛版本、衍生版本和对应提交记录。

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
| [source-bound-schematic](skills/source-bound-schematic/) | 从材料抽取实体/关系/数据，生成或编辑可追溯的科研示意图（SVG/PDF/PNG），带证据表与导出检查 | 开发中，已通过本地合成案例 |

## 技能来源

- 新写的比赛技能直接放在 `skills/`。
- 从 [my-academic-skills](https://github.com/SPYfighting/my-academic-skills) 衍生的版本，必须在技能目录的 `NOTICE.md` 写明来源、原路径、许可证和改动范围。
- 原仓库只读参考，不在本仓库内修改它。

## 使用

技能遵循 Agent Skills 约定：每个目录一个 `SKILL.md`，带合法的 `name` 与 `description` frontmatter。Codex 可把技能目录放到 `~/.codex/skills/`，或直接引用仓库内的路径。

## 许可

本仓库代码采用 MIT 许可证。第三方材料沿用各自许可证，并在对应技能的 `NOTICE.md` 中注明。
