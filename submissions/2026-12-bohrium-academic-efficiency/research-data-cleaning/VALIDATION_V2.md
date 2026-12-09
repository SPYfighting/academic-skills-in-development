# v2 验证记录

日期：2026-12-09。环境：Python 3.12.14，Darwin arm64。验证对象：`outputs/v2/submission/`。本记录只包含本地合成案例和静态包检查，不含正式三案例或平台新评分。

## 1. 最终实际命令与结果

在题目目录执行：

```bash
python3 -B outputs/v2/submission/tests/test_pipeline.py
python3 -B outputs/v2/submission/tests/test_workorder_preflight.py
python3 -B outputs/v2/submission/scripts/validate_submission.py outputs/v2/submission
```

最终组合命令全部退出码 0：

| 项目 | 实际结果 |
|---|---|
| v1 全回归 `test_pipeline.py` | 3/3 通过：发现/契约、清洗证据/不填补、重复运行字节确定性 |
| v2 单变量测试 `test_workorder_preflight.py` | 6/6 测试方法通过，含多个反向 subTest |
| 自带静态包校验 | `status=ok`，25 文件，151829 bytes，`errors=[]` |

未运行平台 dry-run、正式提交、状态查询或任何 git 命令。

## 2. 单变量正向验证

`test_explicit_adapter_is_equivalent_and_preserves_scientific_guards` 从随附原生工单机械构造 `evidence-preserving-workorder/v1`，故意省略 `format`、`encoding`、`delimiter`，确认只由发现结果补入 `csv`、`utf-8-sig`、`,`。

断言结果：

- 预检 `status=ok`、`mode=explicit-workorder`，三组检查均通过。
- 规则清单为 5 个字段、1 个 sentinel 字段、1 个单位字段、1 个 QC 字段、1 个重复规则；原契约字段为 8 个。
- 适配后的字段对象和重复规则与原生工单逐项相等，字段顺序未改变。
- 原生计划运行与适配计划运行的 **全部输出文件相对路径及 SHA-256 字典完全相等**。
- `result.json` 保留全部 8 个原契约字段，`unresolved_output_contract_fields=[]`，七项 QA 通过。
- 同键大小写归一后的 `S-08/s-08` 两行值仍为 `5`、`6`，冲突未删除。
- `S-02` sentinel 与 `S-05` 未知单位结果为空；`S-07` 真值 0 保留；台账含 `duplicate_conflict`、`unknown_unit_to_missing`，无 imputation/interpolation 动作。
- 输入 `data.csv` 运行前后 SHA-256 相同。

## 3. 单变量反向验证

| 用例 | 实际断言 |
|---|---|
| `sentinels` 拼成 `sentinel` | 执行预检报未知键；退出码 1；不生成 `cleaned/`；输入哈希不变；错误结果保留全部原契约字段且 `status=error` |
| 单位规则删除 `factors` | 报 `factors must be a non-empty explicit object`；退出码 1；不生成清洗目录 |
| 重复键改为未声明字段 | 报 `key is not an output field`；退出码 1；不生成清洗目录 |
| source id 改为非字符串数组 | 预检报 `id and path must be nonblank strings`；退出码 1；不生成清洗目录 |
| `contract_values` 使用原契约外键 | 适配预检失败；错误结果保留全部原契约字段 |
| 未知 `schema_version` | 适配失败；错误结果契约完整 |
| 失败后的生成计划 | 两类适配失败均将 `cleaning_plan.json` 置为空 `sources`；再次调用 cleaner 仍退出码 1，不能误跑旧计划，不生成清洗目录 |
| 删除 sentinel/unit/QC/duplicate 规则 | 适配不会恢复或猜补；对应预检计数全部为 0，原生计划中仍无这些规则 |

“省略科学规则”用例只证明不猜补和清单可见，不断言这些省略在真实科学任务中是正确的；真实工单若要求这些规则，Agent 必须显式转录。

## 4. 确定性与实现范围

`test_adaptation_and_adapted_execution_are_byte_deterministic` 实际重复运行适配器，两次 `cleaning_plan.json` 与 `workorder_preflight.json` 字节相同；随后两次清洗输出树的相对路径和文件 SHA-256 完全相同。原 v1 重复执行测试也独立通过。

`diff -u outputs/submission/scripts/clean.py outputs/v2/submission/scripts/clean.py` 显示清洗器仅有三处差异：导入预检、main 中执行预检、预检提前失败时契约 `status=error`。字段清洗、Decimal 单位、QC、重复、质量报告和 QA 函数无差异。

`diff -qr outputs/submission outputs/v2/submission` 仅列出：新增 `prepare_plan.py`、`test_workorder_preflight.py`，以及上述预检集成、目标 URL/包校验和相应 README/SKILL/SUBMISSION/CHANGELOG/schema/architecture/review/example 说明。合成数据、字典、原生工单、发现器和科学规则文件未改。

开发过程中实际发现并修正：预检提前失败的契约 `status` 曾为空；适配 JSON 排序曾改变输出列顺序。最终测试证明两处均修复。另将新增测试中冲突行筛选改为与真实规则一致的 `casefold`，没有改变被测实现。

## 5. 独立包审计

除自带校验外，另运行独立 Python 只读审计，逐文件检查 UTF-8、NUL/二进制控制字符、符号链接、大小、常见 token/private key/Bearer/API key 赋值模式，并计算清单哈希。结果：

```json
{
  "files": 25,
  "bytes": 151829,
  "types": {".md": 11, ".txt": 2, "<none>": 1, ".svg": 1, ".json": 3, ".csv": 1, ".py": 6},
  "symlinks": 0,
  "tree_sha256": "98393c53ba35eb6c1370bdc993dae568ff8c769b595f62e148b8f89d76bb00b0",
  "errors": []
}
```

其中 `<none>` 为 MIT `LICENSE`，SVG 为 UTF-8 文本流程图。该 `tree_sha256` 是本地自定义“相对路径 + 长度 + 内容”的清单哈希，不是 ARM bundle SHA。25 ≤ 50；151829 bytes < 2MB；所有单文件 < 500KB；无二进制提交文件、无凭证命中。

`GITHUB_URL.txt` 第一行已核对为要求的 `research-cleaning-v2.0.0` URL。尝试匿名抓取时工具未能读取页面（抓取服务失败/额度错误），所以 **未验证 HTTP 200 或目标 tag 已公开**。本轮禁止 git，未发布该 tag；正式提交前仍需由有权限流程发布并匿名核验。

## 6. 限制与回滚判定

- 未运行组织方三个固定案例，未做基础 Agent 对照，未获得 v2 Harbor 分数；不得由本地通过推断正式提分。
- 只直接适配显式 JSON `evidence-preserving-workorder/v1` 与原生 v1 schema。其他 schema/非 JSON 仍需忠实人工审核转录，预检不能证明转录语义完整。
- 没有新增 JSON 记录、SQLite、PDF、Office 数据源支持，也未改变统计科学规则。
- 若后续复跑出现 v1 回归失败、适配/原生科学输出不一致、同键冲突被删、未知单位被猜、缺失/无效值被填补、契约字段丢失、非确定性或包审计失败，应整版回滚到未改动的 `outputs/submission/` v1。
