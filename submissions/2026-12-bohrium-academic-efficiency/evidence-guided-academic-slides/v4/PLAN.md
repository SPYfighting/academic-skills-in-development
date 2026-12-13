# v4 假设卡：证据密度感知的页面视觉组织

## 冠军基线与范围

- 实时最终结果：v1 `attempt158519` = **67.6667**（冠军）；v2 `attempt159330` = **65.6667**；v3 `attempt159608` = **62**。v2/v3 均回退，不据此推断官方扣分原因。
- 唯一实现基线：`outputs/v1/submission`（任务给定 v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`）。已从该目录完整复制 **23 个文件、117,983 bytes** 到 `outputs/v4/submission`。
- 计划 tag：`evidence-guided-academic-slides-v1.3.0`。本轮不执行 Git、不提交平台、不 dry-run、不做多轮审核；配额保持 **3/5**。
- 不继承 v2 的论文覆盖硬门，也不继承 v3 的非阻断覆盖清单。

## 新唯一变量

仅改变 `build_deck.py` 的页面视觉组织：以页内 claim/bullets/figure 的实际长度、条数、换行与图片纵横比估计证据密度，将同一主张组织成三个可读层次：

1. **核心结论**：独立的结论带，保留 `claim` 原文，不改写、不截断。
2. **关键数值/要点**：正文占位符保留全部 `bullets`，按文本密度选择宽度、字号与行距；长文优先更宽文本区，不把证据卡 quote 堆到页面。
3. **支持图**：存在真实 `figure_path` 时优先分配给论文原图足够大的等比包含区域，不裁切、不拉伸、不生成替代图；无图页不伪造图区。

证据卡仍完整保存在 `evidence_map.json/.md`。页面只使用原有 `title/claim/bullets`，不增加或删改证据内容。局部编辑仍只更新目标页 title/claim/body/notes；可见 claim 带仅在目标页同步，非目标页签名比较算法不变。

## 固定不变的行为

- `deck_plan.py` 的 v1 页级证据卡、数字/单位、图号和因果范围校验不变。
- `discover_case.py`、`contract.py`、`build_result.py` 不变。
- 图片 `figure_id/path/SHA-256` 双 manifest 和真实字节绑定不变。
- `render_deck.py` 字节不变；`edit_deck.py` 仅增加目标页可见 claim、密度字号和颜色同步，版本、候选提升、非目标比较和失败清理语义不变。
- 页级 evidence map 除 tag 外保持 v1 数据结构和证据内容；不增加覆盖门控。

## 可检验假设与完成判据

**假设**：相同证据输入下，密度感知的三层版面能减少长文挤占与图/文重叠，同时保留全部主张、要点、证据卡和真实图片字节；图多页获得更大图区，文多页获得更宽正文与适配字号。

一次聚焦验证包括：

- 完整四页真实输入：PPTX/PDF/PNG 页数均为 4，逐页打开 PNG；claim/bullets 完整，结果页图像 blob SHA-256 与 manifest 一致。
- 图多/文多真实输入：同一原始论文与模板，结果页包含多个真实图版输入分别验证；文本密集页不溢出，图像页不变形，逐页打开 PNG。
- 局部编辑：仅改 p3 文本/备注，编辑前后非目标页语义哈希完全一致；父版保留，编辑版真实渲染。
- 负面对照：v1 错数字、证据移除和图片字节替换仍被拒绝。
- `work/traces/v4.jsonl` 通过当前 Playground CLI `trace validate`；共享 `preflight.py --smoke` 写入 `work/preflight-v4.json` 且 0 error。

## 风险与回滚

| 风险 | 判据 | 处理 |
|---|---|---|
| 新增 claim 带影响局部编辑定位 | title/body 找不到、claim 被意外改写或非目标签名变化 | 回退该布局改动；不接受编辑版 |
| 长文仍溢出或图被裁切 | 文本适配检查失败、真实 PNG 出现重叠/裁切 | 只调整布局参数并重跑受影响样例 |
| 证据或图片绑定被改变 | evidence cards/manifest/图像 blob 与 v1 校验结果不同 | 回退到 v1，禁止以视觉优化为由放宽校验 |
| 重新引入覆盖变量 | 出现 v2/v3 coverage 文件或覆盖门控 | 删除该接线，保持 v4 单变量 |

若假设失败，回滚基线始终为 v1 冠军，不在 v2/v3 上继续叠加功能。
