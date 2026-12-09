# Traceable Literature Cleaning v1.0.0

一个可加载、真正可运行的文献抽取表清洗 Skill。重点不是“把数值改掉”，而是让每处改动都能沿 **输入行 → 原值/精度 → 规则编号/公式 → 原始文献定位** 复核，并把不敢确认的内容留给人工。

## 能力范围

- 版本化字段别名、精确同义词、单位定义、前缀与目标单位覆盖规则；
- 标量、科学计数法、`×10^n`、区间、`±`、近似/不等号与千分位解析；
- 复合单位、数量级前缀、量纲检查和摄氏/华氏仿射温度换算；
- 原值、原单位、Decimal 全值、有效数字元数据与展示精度分离；
- 输入行身份、CSV 行号/JSON 路径、DOI/页/表/段落/图/证据文本绑定；
- 有身份证据的重复抽取排除，无身份证据的候选保留，独立实验上下文隔离；
- 缺值、未知单位、字段冲突、同来源数值冲突与未映射字段报告；
- 可统计 CSV、分析就绪 CSV、行级变更记录和 `output_contract` 感知的 `result.json`；
- 仅 Python 标准库，确定性输出，无网络与第三方包依赖。

## 快速开始：最小合成示例

在本目录运行：

```bash
python3 scripts/clean.py \
  --case-dir examples/synthetic_case \
  --rules examples/synthetic_case/case_rules.json \
  --output examples/synthetic_output
```

该命令会重新生成 `examples/synthetic_output/`。示例含 11 个合成行，覆盖复合单位 `mg/mL`、`ug/mL`、`kg/m^3`，`1.2×10^3`，区间 `2.10–2.30`，同一来源记录的重复抽取，不同 `experiment_id` 的独立重复实验，未知单位 `flurble`，缺值及同来源冲突。DOI 和所有数据均为合成示意，**不是正式测试答案**。

预期摘要：9 行实际换算；1 个重复副本从分析表排除；E5/E6 两个独立实验均保留；1 行未知单位、2 行冲突、1 行缺值进入复核；6 行分析就绪；整体状态为 `partial`，基础契约检查通过。

运行测试：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

测试覆盖数值/单位函数、代表性端到端案例、两次运行逐字节一致、case/task/schema/CSV 自动发现，以及空输入诚实失败。

## 实际调用

```bash
python3 scripts/clean.py --case-dir /input \
  --rules /app/work/case_rules.json --output /app/output
```

如果自动发现不足，显式指定实际文件：

```bash
python3 scripts/clean.py \
  --case /input/case.json --task /input/task.md --schema /input/schema.json \
  --records /input/extracted.csv --rules /app/work/case_rules.json \
  --result-overrides /app/work/result_overrides.json --output /app/output
```

参数：

- `--case-dir`：默认 `/input`；发现 `case.json`/`input.json`、`task.md`、常见 schema 文件名、内嵌或引用表格；
- `--records`：显式 CSV/TSV/JSONL/JSON，适用于非标准材料结构；
- `--rules`：可重复；在默认规则之后按顺序深度覆盖，每个文件必须有 `version`；
- `--result-overrides`：只用于从实际材料得到的案例专属回答或契约字段，不得用来掩盖冲突；
- `--output`：默认 `/app/output`；
- 返回 0：有记录且基础契约检查通过；返回 2：空输入或仍有契约缺口，仍会尽可能留下结构化部分结果。

## 输出字段

| 输出 | 关键字段/用途 |
|---|---|
| `cleaned.csv` | `row_uid`, `input_row_id`, `raw_value`, `raw_unit`, `value/lower/upper`, `unit`, `precision_json`, `conversion_formula`, `source_json`, `raw_json`, `issues`, `duplicate_status`, `analysis_ready` |
| `analysis_ready.csv` | 排除错误、冲突和确认重复副本后的统计输入；候选重复默认保留并标记 |
| `changes.csv` | 原字段/值、新值、动作、规则 ID/版本、公式、来源 |
| `review.csv` | 待确认代码、严重度、解释、行身份、分组和来源 |
| `unmapped_fields.csv` | 未映射列名；原值没有丢弃 |
| `result.json` | 原始 `case_id`、状态、完整记录、来源、不确定性、变更、统计、产物名、输入 SHA-256、契约检查 |

数值在 JSON/CSV 中以十进制字符串保存，避免二进制浮点改变字面值。`value` 是完整计算值，`value_display` 按原始有效数字展示；二者都保留，原始字面量另存于 `raw_value` 和 `raw_json`。

## 规则维护

`rules/default.v1.json` 是默认字典与单位表。案例规则只添加实际任务明确允许的内容：

```json
{
  "rule_set": "my-reviewed-case",
  "version": "1.0.0",
  "fields": {
    "property": {
      "rule_id": "CF201",
      "priority": 70,
      "aliases": ["property", "metric", "measured quantity"],
      "synonyms": {"mass density": "density"}
    }
  },
  "unit_targets": {"density": "g/cm^3"},
  "duplicate": {
    "context_fields": ["material", "property", "condition", "method", "experiment_id", "replicate_id"]
  }
}
```

- 字段名先 NFKC、大小写与标点规范化，再精确匹配；同义词也是精确匹配，不做模糊科学推断。
- 目标单位为空时只做数值/单位规范化，不自行挑选科学目标。
- 新单位需给出量纲和相对基础单位的十进制比例；温度等仿射单位需 `add` 与 `affine`。
- 修改规则时升级 `version`，复用稳定 `rule_id`，并在变更说明写适用条件和失效边界。

## 去重判定边界

确认重复抽取需要：非空相同 `source_record_id` + 相同来源/实验上下文 + 相同规范化值。只标记后续副本为不可分析，原行仍留在 `cleaned.csv`。没有共同来源行身份时只产生候选，不自动删除。`experiment_id`、`replicate_id`、条件或方法不同会进入不同上下文；同值不合并。相同来源行与上下文出现不同值时，整组进入冲突复核。

## 已知限制

- 通用默认词典不是完整科研本体，新领域需审阅字段/同义词；未映射字段会报告。
- 单位解析不支持任意括号表达式、对数单位和注释混合单位；这些值留空并进入复核。
- 千分位逗号严格校验，`1,23` 等小数逗号歧义不会猜；区间倒置会拒绝。
- 基础契约检查覆盖必填、常见类型和枚举，不是完整 JSON Schema 验证器；嵌套领域约束仍需 Agent 对照原任务。
- 自动发现偏向常见表格结构；复杂嵌套材料需 `--records` 或先转换成保留原始身份的表。
- 工具不判断科学上哪个冲突值正确，也不把单位一致解释为实验条件一致。

## 文件导航与许可

- Agent 入口：`SKILL.md`
- 方法/评审架构：`docs/ARCHITECTURE.md`
- 提交摘要：`SUBMISSION.md`
- 开源调研与复用边界：`NOTICE.md`
- 版本记录：`CHANGELOG.md`
- 许可：MIT，见 `LICENSE`
