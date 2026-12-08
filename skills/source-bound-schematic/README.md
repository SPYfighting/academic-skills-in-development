# source-bound-schematic

从科研材料抽取实体、关系、数据和图面约束，生成或编辑可追溯的科研示意图。输出可编辑 SVG、PDF、PNG，以及逐元素证据、修改记录和 QA。

![示例图](../../docs/example.png)

> 合成示例，不是正式测试案例。

## 入口

- Agent 工作流：[`SKILL.md`](SKILL.md)
- 评审说明：[`../../docs/README.md`](../../docs/README.md)
- 架构与设计：[`../../docs/architecture.md`](../../docs/architecture.md)
- 版本与分数：[`../../CHANGELOG.md`](../../CHANGELOG.md)
- 来源与许可：[`NOTICE.md`](NOTICE.md)

## 快速开始

```bash
python scripts/run.py discover --input /input --work /app/work
python scripts/run.py autospec  --input /input --work /app/work
python scripts/run.py render   --spec /app/work/spec.json --input /input \
  --work /app/work --output /app/output
```

## 输出

`figure.svg`、`figure.pdf`、`figure.png`、`evidence.json`、`changes.json`、`qa.json`、`result.json`、`run.log`。

## 比赛记录

- 最佳提交：attempt `150305`，Harbor 69/100，v3 commit `44648ad`
- 五轮版本与分数：见 [`../../CHANGELOG.md`](../../CHANGELOG.md)
- 题目：`challenge-98e5a474`（Bohrium Playground / 12 月赛科研绘图）
