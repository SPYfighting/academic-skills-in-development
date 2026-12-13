# 关系图 v3 验证记录

日期：2026-12-13。范围：只验证本地确定性实现和合成 mock；`official_score=false`，不是官方隐藏案例或真实生图模型结果。

## 基线、分支与变更边界

- 从 v2 冠军包 `outputs/v2/submission` 原样复制到 `outputs/v3/submission`，复制时两边均为 **17/17 文件**；未使用 Git。
- v2：attempt `157566`，最终 **88/100**，`scoreIsFinal=true`；v1 attempt `156830=87`，delta=**+1**。配额 **2/5**，v3 未提交。
- 基线 commit：`6b2d3b56633c001222a151108165765e4a73b462`；基线 tag：`relationship-graph-arrow-layout-v1.1.0`。
- v3 计划 tag：`relationship-graph-arrow-layout-v1.2.0`；`GITHUB_URL.txt` 已更新到该计划 tag。因本轮明确不 Git、不发布，该链接未做匿名 HTTP 200 验证，也不声称远端 tag 已存在。
- 文件哈希对比显示 v2→v3 只有 9 个文件变化：两个实现文件 `scripts/graph_geometry.py`、`scripts/graph_skill.py`，以及 `SKILL.md`、`README.md`、`SUBMISSION.md`、`CHANGELOG.md`、`GITHUB_URL.txt`、两份 `references/` 文档。`contract.py`、路由案例 schema、LICENSE、NOTICE、示例等其余 8 个文件保持不变。

## 实现核对

1. 每条布局边包含稳定 `source_port`/`target_port`：端口 ID、绑定的原源/目标节点 ID、边侧、归一化 offset、当前 x/y；路线首末点必须等于对应端口。
2. `synchronize_ports` 在节点移动/缩放后按当前几何重算所有关联端口及路线首末点，不改 `source`/`target`、中间路由点或标签；标签单独移动不改变端口。同步后仍须运行节点避障/画布检查，不能借同步掩盖碰撞。
3. 验证拒绝错绑节点、陈旧端口坐标、孤立首末点、自环同端口、布局与权威 manifest 的科学关系漂移。SVG 检查同时比较节点矩形、完整 polyline 路线和端口，并检查单向/双向 marker。
4. v2 的节点尺寸、层级、路由候选、通道、标签放置、固定画布、动态 result 和真实图像工具流程均未改；未新增边—边交叉消除算法，未增删或推断科学关系。

## 最终聚焦自验

命令：

```powershell
python work/run_selftest_v3.py
```

最终结果：**20/20 通过，0 失败**。其中保留 v2 的 16 项回归，新增 4 个聚焦测试函数；新增测试内包含 8 个独立负例。轨迹末行明确记录 `test_count=20, passed=20, failed=0, official_score=false`。

### 正向与真实 SVG/PNG

- **稠密/交叉/长标签**：9 个节点、12 条边，含跨行交叉、跨层通道、自环、两条双向边、长节点标签和长边标签。节点/边的 ID、源、目标、方向和标签与权威 manifest 完全相等；每条首末点均落在原源/目标端口，自环两端不同。
- 对同一稠密产物分别运行 PNG validate 和 SVG validate；最终 `qa.json` 的 `manifest`、`authoritative_match`、`layout_match`、`layout_geometry`、`image`、`visual_review`、`contract_artifacts`、`contract_result_fields` **8/8 均为 true**，errors/warnings 均为空。
- 实际生成并打开 `work/selftest-v3/dense-topology/output/relationship.png`：**3996×638 px，17,590 bytes**，SHA-256 `1b2bf17562d9b5ef38128542b173ea5aca3eeb4a478cd301828a8011a81304f1`。目视确认 9 个节点、长文本、自环和双向箭头存在，连线未穿越节点。对应 `relationship.svg` 经 XML/几何/marker 检查。
- **移动/缩放/标签移动**：最小 TB 案例中将节点 B 移动 `(+37,+29)` 并缩放 `(+20,+8)`；所有关联端口和首末点同步，科学关系四元组不变。随后单独移动 E1 标签，两个端口及首末点逐值不变。完整 mock/validate 通过。
- 实际打开移动后的 300×548 PNG，两个关联箭头仍接触 B。该刻意移动使 E2 出现 `label overlaps node B` 和 `label intersects connector E2` 两个非阻断 warning；结果如实保留，未声称标签无遮挡。

### 负例（全部按预期 exit 1 / failed）

| 负例 | 实际拒绝原因 |
|---|---|
| 端口错绑到其他节点 | `node_id does not match` |
| 节点几何变化后保留陈旧端口坐标 | `coordinates are stale` |
| 路线首点脱离 source port | `detached from source_port` |
| 自环末点篡改为首点 | self-loop 端口必须不同，且路线几何失败 |
| 布局边源/目标互换 | `layout source mismatch` |
| SVG 首点/路线篡改 | `SVG connector route` 且源端点未接触端口 |
| 单向边错加起点箭头 | `unexpected start marker` |
| 双向边缺起点箭头 | `bidirectional markers missing` |

负例均生成 `qa.ok=false`、`result.status=failed`；没有用人工改写 QA 的方式制造通过。

## Trace CLI

实际文件：`work/traces/v3.jsonl`，232 行，全部为本轮重新生成的 `reused:false` 事件。SHA-256：`51e3d3ccbf5772f673c9e57d0dc00cbd1b4d9fba8ed929ccabbf028e08b6e476`。

执行：

```bash
playground trace validate --trace /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研绘图-关系图箭头校正与版面重排/work/traces/v3.jsonl
```

通过 WSL login shell 调用已安装 CLI，结果：`jsonl_events=232`、`usable_events=232`、`valid=true`。

## 共享 preflight --smoke

执行共享脚本（非本题副本）：

```bash
python3 /mnt/d/AI/task/玻尔比赛/bohrium/helpers/preflight_pkg.py \
  /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研绘图-关系图箭头校正与版面重排/outputs/v3/submission \
  --smoke --json /mnt/d/AI/task/玻尔比赛/题目/2026-12学术效率-科研绘图-关系图箭头校正与版面重排/work/preflight-v3.json
```

最终报告：`ok=true`、**17 个文本文件、112,921 bytes、最大文件 54,094 bytes、0 error、0 warning**；`work_initially_empty=true`，只读 Skill 副本 smoke `exit_code=0`，生成有效 `result.json`（核心字段 `outputs`）。证据：`work/preflight-v3.json`。

## 未做与边界

- 未执行 Git、推送、tag 发布、dry-run 或正式提交；v3 没有 attempt id、bundle 或官方分数，配额仍为 **2/5**。
- 未运行真实 Harness 生图模型或官方隐藏案例；mock 证据不能推断 v3 官方提分。
- 显式端口解决连接归属与几何同步，不保证消除所有边—边交叉；节点移动造成的标签/连接器 warning 仍需真实视觉修复或披露。
