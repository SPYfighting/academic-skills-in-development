# 科研数据可视化 Skill — 第 5 次（最后一次）提交候选

- Challenge：`challenge-9562cc8d`
- ARMI：`ARMI:2611.000056v1`
- Skill：`research-data-visualization`
- 候选版本：`v5.0.0-single-visual-qa-export`
- 状态：**本地候选，未执行平台提交，未执行 git 操作**
- 分数基线：v1=68.3333，v2=68.3333，v3=71.0（冠军），v4=67.6667（回退）
- 冠军 Skill commit：[`af05f093fb7533f57546d5b2d5cb45405969ea09`](https://github.com/SPYfighting/academic-skills-in-development/tree/af05f093fb7533f57546d5b2d5cb45405969ea09/skills/research-data-visualization)

## 好任务

v4 的计数选型改动相对冠军回退 3.3333 分，因此本候选严格回到 v3 代码，不继承该改动。最后一次只收尾稳定性、导出、文档和加分链接，不增加图型、统计或规划功能。

## 好作品

### 唯一改动：补齐单图 rendered visual-QA 导出链

v3 文档要求所有任务交付并查看 `visual_qa/page-1.png`，但代码只在多面板分支生成它。冠军原始代码在单图契约案例中得到 success 与 QA 24/24，却没有 `visual_qa/` 或 `result.outputs.visual_qa`。

v5 只修复这一交付一致性问题：

1. 单图最终 PDF 优先经 `pdftoppm` 生成 `visual_qa/page-1.png`；无该工具时复制最终 300 dpi PNG，并在 JSON 记录实际 `method`。
2. 单图 `result.outputs` 与 artifacts 增加已有契约中的 `visual_qa` 路径；失败如实写 warnings/uncertainties。
3. 有图结果的 required QA 统一检查 visual-QA JSON 与 page PNG；多面板行为保持不变。

未改变自动选型、v4 计数逻辑、统计、清洗、plan 解析、画布或既有图面。单图对照的 `plan.resolved.json` 和绘图 CSV 与 v3 完全一致，SVG/PNG SHA-256 也分别一致。

### 调用

```bash
python /skills/weekly-skill/scripts/run.py all --input /input --work /app/work --output /app/output
```

## 好效果

| 本地案例 | v5 结果 |
|-|-|
| 中文长表（缺失/重复/时间/分组） | 37/37 QA |
| UCI Iris CSV | 36/36 QA |
| UCI Wine SQLite | 37/37 QA |
| 宽表时间序列（单图） | 24/24 QA，含 visual QA |
| Excel/JSON 发现（单图） | 24/24 QA，含 visual QA |
| 单位 + SEM + ANOVA + JSON Schema（单图） | 25/25 QA，含 visual QA |
| v3 双面板 183 mm 设计案例 | 37/37 QA |
| 显著性（单图） | 25/25 QA |
| 损坏 plan | 24/24 QA，自动降级并保留警告 |
| 无数据 | 预期 partial，0 图，不伪造产物 |
| 契约覆盖冲突 | 无 required failure，保留 1 个既有 warning |
| 两个随包示例 | 37/37、25/25 QA |
| 单图无 `pdftoppm` 降级 | 25/25 QA，`png-copy-300dpi` |

完整隔离回归 13/13 符合预期。复合 PDF 宽度 182.9999 mm、PNG 2161 px / 299.9994 dpi；单图 PDF 宽度 89 mm、PNG 1051 px / 299.9994 dpi。已实际查看单图、中文、Iris、Wine 与双面板关键渲染页，未见遮挡、截断或空白图。

以上是本地验证，不是隐藏分数或平台状态。假设卡、命令和证据分别见 `work/v5-收尾方案与假设卡.md`、`work/v5-验证记录.md`（本题工作目录，不在提交资源内）。

## 合规与边界

- 完整提交根目录审计通过：32 个文件、169,592 bytes（约 0.162 MiB），最大单文件 51,457 bytes；全部严格 UTF-8 文本，无 `__pycache__`、二进制、符号链接或凭证。
- 两个示例均为合成示例，不是正式测试答案。
- `GITHUB_URL.txt` 第一行使用指定 `research-data-visualization-v5.0.0` 分支链接。因本轮禁止 git/推送，不声称该分支已经公开或 HTTP 200。
- 若回归、视觉检查或包审计失败，本候选标记 not ready，不再提交或追加新功能；v3 仍为冠军。
