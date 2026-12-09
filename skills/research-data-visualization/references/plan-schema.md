# Plan schema

`plan.json` 是可选文件。没有它时 Runner 自动选型。最简单格式：

```json
{
  "case_id": "optional-case-id",
  "charts": [
    {
      "id": "chart_001",
      "chart_type": "scatter",
      "source_id": "data.csv::root",
      "x": "petal length (cm)",
      "y": "petal width (cm)",
      "hue": "species",
      "title": "Petal dimensions by species",
      "x_label": "Petal length (cm)",
      "y_label": "Petal width (cm)",
      "regression": true,
      "width_inches": 3.5,
      "dpi": 300
    }
  ]
}
```

## 字段

| 字段 | 类型 | 说明 |
|-|-|-|
| `id` | string | 唯一图号；缺省自动生成 |
| `chart_type` | string | `scatter`, `line`, `bar`, `box`, `hist`, `heatmap`, `count` |
| `source_id` | string | `case_profile.json` 中的表 id，如 `data.csv::root`、`wine.sqlite3::wine` |
| `x`, `y` | string | 精确列名；不得使用不存在的别名 |
| `hue` | string/null | 分组列；颜色之外同时使用 marker/linestyle/hatch |
| `series` | string[] | 宽表折线/柱/箱图的多个值列；Runner 自动转长表 |
| `columns` | string[] | 热图数值列 |
| `error` | string | 柱图 `sd`（默认）、`sem`、`ci95`、`none` |
| `aggregate` | string | 柱图默认 `mean`；当前基线按均值汇总 |
| `significance` | object | 可选：`{"test":"mannwhitney","alpha":0.05}`；支持 Welch t、Mann-Whitney、ANOVA、Kruskal-Wallis |
| `filters` | object | 列名到值/值数组的等值过滤 |
| `drop_duplicates` | bool | 默认 false；true 时删除完全重复行并记录 |
| `drop_missing` | bool | 默认 true；只剔除绘图必需字段缺失行并记录，不插补 |
| `outlier_policy` | string | 默认 `keep`；`remove_iqr` 时按 1.5×IQR 删除并记录 |
| `log_x`, `log_y` | bool | 仅全正数据使用，否则回退线性并记录 |
| `bins` | int/string | 直方图 bin 数或 `auto` |
| `density` | bool | 直方图是否密度化 |
| `method` | string | 热图 `pearson`（默认）或 `spearman` |
| `x_label`, `y_label`, `unit_x`, `unit_y` | string | 精确标注；单位不得凭空添加 |
| `title`, `caption`, `rationale` | string | 图题、额外图注、选型理由 |
| `width_inches`, `height_inches`, `dpi` | number | 默认 3.5×3.2 inch / 300 dpi；热图默认 5.5×4.2 |

## 示例：分组柱图与显著性

```json
{
  "charts": [
    {
      "id": "group_comparison",
      "chart_type": "bar",
      "source_id": "measurements.csv::root",
      "x": "group",
      "y": "response",
      "error": "ci95",
      "aggregate": "mean",
      "significance": {"test": "mannwhitney", "alpha": 0.05},
      "title": "Response by group",
      "caption": "Bars show group means; error bars show 95% t confidence intervals."
    }
  ]
}
```

## Figure contract

可在 plan 顶层增加 `figure_contract`，字段见 `figure-contract.md`。它控制核心问题、面板角色、hero panel、目标物理宽度、统计口径与审稿风险。未提供时 Runner 会生成保守草稿，不推断因果结论。

不要把 `output_contract` 复制进 plan；Runner 会从 `case.json` 自动读取并填充 `result.json`。
