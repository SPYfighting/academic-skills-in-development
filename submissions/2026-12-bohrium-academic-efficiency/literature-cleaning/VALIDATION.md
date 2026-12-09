# 首次基线验证记录

运行环境：Python 3.12.14；Darwin 25.5.0 arm64。所有命令在题目目录执行。未访问平台提交接口，未运行 `playground submit`，未执行 `git push`。

## 1. 代表性合成案例

```bash
PYTHONDONTWRITEBYTECODE=1 python3 outputs/submission/scripts/clean.py \
  --case-dir outputs/submission/examples/synthetic_case \
  --rules outputs/submission/examples/synthetic_case/case_rules.json \
  --output outputs/submission/examples/synthetic_output
```

最终退出码 0，stdout 摘要：

- `case_id=synthetic-cleaning-v1`；`status=partial`；`contract_validation.valid=true`。
- 输入 11；实际换算 9；分析就绪 6；确认重复副本排除 1；独立重复 E5/E6 均保留。
- 未知单位 1；冲突行 2；缺值行 1；复核行 4（未知 1 + 缺值 1 + 冲突 2）。
- 无未映射字段。

重点断言：

- `1.20 mg/mL → 1.2 g/L`，展示 `1.20`；`1.2×10^3 ug/mL → 1.2 g/L`。
- `2.10–2.30 kg/m^3 → 0.0021–0.0023 g/cm^3`，展示 `0.00210–0.00230`。
- s04/s05 共享来源行、上下文和换算值，s05 为 `confirmed_duplicate` 且不进入分析表。
- s06/s07 数值相同但 experiment_id 不同，均为 unique 且分析就绪。
- s08 为 `unknown_unit`，标准值为空；s09/s10 为 `source_record_conflict`；s11 缺值且无换算公式。
- 原始值、有效数字、公式、规则 ID 和 JSON 路径/原文定位均在输出中。

## 2. 单元与集成测试

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s outputs/submission/tests -v
```

最终结果：`Ran 7 tests in 0.215s`，`OK`。

1. `test_magnitude_interval_and_precision`：数量级、区间、有效数字、小数逗号歧义。
2. `test_compound_units_and_affine_temperature`：复合单位及 °C → K。
3. `test_unknown_and_incompatible_units_never_produce_values`：未知单位与量纲冲突拒绝。
4. `test_representative_case_and_duplicate_boundaries`：上述端到端及溯源断言。
5. `test_byte_determinism`：六个核心输出两次运行逐字节相同。
6. `test_discovers_case_task_schema_and_csv`：自动发现和 CSV 契约。
7. `test_empty_input_is_honest_partial_artifact`：退出 2、`unable_to_determine`、零记录不造值。

开发中实际发现并已修复：未知源单位曾被误归类为目标转换错误；缺值曾生成无意义公式；`1,23` 曾被拆成标量与伪单位；展示值曾丢失有效数字末尾零。最终测试是在这些修复后通过。

## 3. Frontmatter、JSON 与 URL

执行 Python 结构检查并用 Ruby `YAML.safe_load` 实际解析 `SKILL.md` frontmatter；遍历解析全部 JSON、核对 URL 第一行。结果：

```text
frontmatter=valid name/description; json=valid; github_url=exact
YAML safe_load: valid name/description
```

## 4. 提交包约束审计

对 `outputs/` 递归执行 Python 字节审计：UTF-8 解码、文件计数、单文件/总大小、符号链接；另用正则搜索常见 token/API Key/private key 模式，无匹配。

最终结果：20 个文件，总 499,691 bytes；最大文件 337,391 bytes（合成 `result.json`）；0 符号链接；全部 UTF-8；满足 ≤50、单文件 ≤500KB、总 ≤2MB。最终限定 outputs 的扫描也未发现凭证模式或作者本机绝对路径。

曾用 `py_compile` 做语法检查并产生两个 `__pycache__`；已核对绝对路径后删除。后续测试均设置 `PYTHONDONTWRITEBYTECODE=1`，最终包无二进制缓存。

## 5. 未做事项与限制

- 未运行平台固定案例、基础 Agent 对照、Harbor 或 dry-run；没有正式分数、attempt id 或开源附加分结论。
- 未 push，因此指定 GitHub 分支链接是要求填写的目标地址，不宣称已发布或已验证 HTTP 200。
- 通用发现器不覆盖任意复杂嵌套材料；需要 `--records`。基础契约检查不是完整 JSON Schema 验证器。
- 默认规则没有科学目标单位，领域本体有限；新案例须从实际 task/schema 添加审核规则。
