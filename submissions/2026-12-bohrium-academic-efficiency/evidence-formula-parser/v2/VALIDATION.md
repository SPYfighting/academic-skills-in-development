# v2 验证记录：可执行复算见证

- 日期：2026-12-13（Asia/Shanghai）
- 本地版本：`v1.0.4`；计划 tag：`formula-parser-v1.0.4`
- 冠军基线：attempt `156936`，最终分 `63.6667/100`；commit `58ea84cf7dd5adbabde6cfc1c638b4053287f05d`；tag `formula-parser-v1.0.3`
- 包目录：`outputs/v2/submission/`
- 范围：只新增复算见证、公式回链、纯符号未复算原因、文档和验证；没有执行 Git、外部发布、平台 dry-run 或平台提交。
- 证据边界：以下全部使用本地合成输入，不是官方案例、隐藏测试、平台分数或实验验证。

## 实现核对

1. 新增 `scripts/witness_core.py`，不二次执行公式，只把 `formula_core` 的真实结果或异常渲染为见证。
2. 每个数值检查生成一个 `recomputation_witness`，并汇总到 `result.json.recomputation_witnesses` 与 `recomputation_witnesses.json`。
3. 完成计算的见证包含：输入原值/原单位、SI 比例和换算步骤、显式 SI 代入式、真实中间步骤、实际/期望结果、量纲状态、误差、容差、比较式和通过状态。
4. 绝对误差/容差采用 `expected_unit` 对应的 SI 单位；相对误差/容差为无量纲，比较式为 `abs(actual-expected)/max(abs(expected),1e-30)`。
5. `formula_id` 同时保留在数值检查和见证中；真实链接为 `resolved`，缺失链接为 `unresolved` 并迫使 partial/QA failed，未声明链接不猜测公式。
6. 每个公式保留原解析并新增 `recomputation`：有链接时汇总见证；无链接时给出 `not_recomputed` 原因，也支持计划声明 `symbolic_only` / `insufficient_data` 及原因。
7. 除零、非正数对数、负数实数开方、缺失输入、未知单位及表达式内量纲不一致均输出 `unable_to_determine`、明确原因和 `result=null`，不填 0、不伪造通过。
8. 所有见证明确 `experimental_validation=false`；符号解析、符号化简和确定性复算均不表述为实验验证。
9. 字节哈希比较确认以下冠军算法文件与 v1 完全相同：`discover.py`、`mathml_core.py`、`unit_core.py`、`formula_core.py`。变量表、推导、证据和契约回填结构保留；`run.py` / `result_core.py` 仅增加见证装配与 QA。
10. `GITHUB_URL.txt` 已改为计划不可变链接 `formula-parser-v1.0.4`。因本任务禁止 Git/发布，该 tag 尚未创建或推送，未做匿名 HTTP 200 验证，不能声称公开链接已生效。

## 合成自测

实际命令：

```powershell
python -B work/run_v2_selftest.py
```

结果：**97/97 通过，失败 0**。

- 冠军回归：64/64，通过报告 `work/v2-v1-regression-report.json`。
- 新增见证：33/33，通过报告 `work/v2-selftest-report.json`。
- 正例：`2 mA × 1000 ohm` 的见证含 `2 mA = 2 × 0.001 A = 0.002 A`、`1000 ohm`、SI 代入式、真实计算步骤和结果 `2.0`；量纲与容差均 `passed`，公式 `eq-ohm` 回链成功。
- 负例与边界：期望量纲不一致、表达式内量纲不一致、绝对容差失败、相对容差、除零、`log(0)`、`sqrt(-1 m^2)`、缺失数值、未知公式链接均符合预期。
- 纯符号：未绑定检查得到 `not_recomputed`；来源计划声明的 `symbolic_only` 和 `insufficient_data` 均保留原因，未补造输入或结果。
- 导出：`recomputation_witnesses.json` 存在并登记到 `artifacts`；`numeric_results` 等原契约别名保留，新增 `recomputation_results` 别名。
- 示例 JSON：`examples/case.json`、`formula_plan.json`、`example_output.json` 均实际解析成功。

## 共享 preflight 与空目录 smoke

实际通过 WSL 执行：

```bash
python3 -B /mnt/d/AI/task/玻尔比赛/bohrium/helpers/preflight_pkg.py \
  /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-文献阅读-公式解析推导与复算/outputs/v2/submission \
  --smoke --json /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-文献阅读-公式解析推导与复算/work/preflight-v2.json
```

结果见 `work/preflight-v2.json`：

- 静态：`ok=true`，`errors=[]`，`warnings=[]`。
- smoke：`ok=true`，`work_initially_empty=true`，退出码 0，`stderr` 为空。
- 运行产物：`result_json=output/result.json`，契约校验通过。
- smoke 合成正例：`status=success`，`formulas=2`，`supported_formulas=2`，`numeric_checks=1`，`recomputation_witnesses=1`，见证 `passed=1`，`errors=[]`，`uncertainties=[]`，`qa=passed`。
- 平台不接受 `.xml` Skill 资源，因此 smoke 只在临时工作目录把合成的 `.mathml.txt` 复制为运行时 `source-formulas.xml` 并同步计划来源；提交包仍不含 `.xml`，解析算法未改。

## Trace CLI 校验

Windows PATH 无 `playground`；改用现有 WSL `/home/dev/.local/bin/playground` 实际执行 `trace validate`，结果保存于 `work/trace-v2-validation.json`：

- trace：`work/traces/v2.jsonl`
- 格式：`jsonl`
- 事件：69
- 可用事件：69
- `valid=true`

## 包体

最终共享 preflight 与独立哈希核对一致：

| 指标 | 结果 |
|---|---:|
| 文件数 | 24 / 50 |
| 总字节 | 97,809 / 2,097,152 |
| 最大单文件 | 20,711 / 512,000 字节 |
| 符号链接 / 缓存 / 非白名单扩展 | 0 |
| UTF-8、凭据、个人路径、frontmatter、路径与 GitHub 静态检查 | 通过 |
| 包树 SHA-256 | `cbddcbddb32cda676d6ca41ddd1c2f4d79fd2d2b8534cebba45a115b665b2131` |

包树哈希方法：按相对 POSIX 路径排序，对每个文件依次哈希 `相对路径 UTF-8 + NUL + 文件字节 + NUL`。这是本地目录内容指纹，不是平台 ARM bundle SHA。

## 未执行事项与配额

- 未执行 Git commit/tag/push；`formula-parser-v1.0.4` 仅为计划 tag。
- 未执行平台 dry-run、提交或分数查询；没有新 attempt、新 bundle 或新官方分数。
- 因未提交，本地操作不消耗配额；沿用用户给定基线配额 **1/5，剩余 4**。
- 公开 tag 的匿名访问与平台 dry-run 必须在后续单独授权的发布/提交阶段完成，当前不宣称已验证。
