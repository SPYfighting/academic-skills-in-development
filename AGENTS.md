# 仓库规则

本仓库只存放比赛相关的技能与提交产物，不存放个人稳定版技能库。

## 范围

- 所有 Bohrium Playground 及其他比赛的技能、脚本、示例、提交记录都放在本仓库。
- 不为单道题或单场比赛新建仓库；新比赛在 `submissions/` 下新增期次目录。
- [my-academic-skills](https://github.com/SPYfighting/my-academic-skills) 只读参考，禁止直接修改或把本仓库改动推回原仓库。

## 技能目录

- 每个技能一个独立目录：`skills/<skill-name>/`。
- 必须有 `SKILL.md`，frontmatter 包含合法的 `name`、`description`。
- 运行依赖、输入输出、失败处理和验证方式写清楚；脚本与说明保持同步。
- 从其他仓库衍生的代码必须保留许可证，并在 `NOTICE.md` 注明来源、提交号和改动。
- 不提交 token、密钥、个人路径或未公开数据。

## 提交记录

- 每道题一个目录：`submissions/<period>/<challenge>/`。
- 记录 challenge id、ARMI 编号、提交路线（Harbor/平台 API）、attempt id、分数、失败原因和所用 skill 的 commit。
- 提交产物与技能版本必须能对应；不覆盖旧记录。

## 质量要求

- 技能先在本地用真实或代表性样例跑通，再提交。
- 不编造运行状态、分数或科学数据。
- 资源保持在比赛限制内；二进制大文件不进 Git。
