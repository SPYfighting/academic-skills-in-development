# task-boundary-router v1.2.0

一个面向自然多轮科研写作的轻量 Skill：每轮、每个交付件分别识别动作、对象、来源、版本和授权范围，再交付真实文本。本版从 v1 冠军基线出发，唯一新增变量是“跨轮紧凑状态继承账本”；不包含 v2 的“用户可见执行优先”改动，也不包含高密度硬门控、双候选择优或通用文风优化。

- Slug：`task-boundary-router`
- 发布标识：`task-boundary-router-v1.2.0`
- 运行依赖：Python 3.9+ 标准库；无网络、账号或 API Key
- 入口：`SKILL.md`

## 安装与初始化

评测挂载路径为 `/skills/weekly-skill`，提交入口路径为 `/app/submission`。两者都支持；每个新 shell 都先初始化，不依赖调用时的当前目录。

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/SKILL.md" ]; then
  SKILL_DIR=/app/submission
fi
python3 "$SKILL_DIR/scripts/boundary_router.py" --help
```

宿主通过自身 Skill 机制加载 `SKILL.md`。加载一次后持续应用于后续轮次，不要求每轮重新加载。

## 使用流程

1. 只向 Agent 展示当前请求、已发生历史和本轮附件，不提前读取未来请求。
2. 对每个交付件独立确定 `action/object/source/version/scope`；引文、忠实译稿和投稿正文不得共用一个清稿开关。
3. 同案例内维护内部紧凑账本，逐件记录已完成动作及实际 `source/version/scope`；当前轮仅覆盖明确改变的字段，未改变字段继承，最初源/新版源切换必须显式。
4. 忠实翻译、原样摘录和只判断按原任务交付；引用材料里的建议不构成编辑授权，账本也不扩张历史授权。
5. 只有动作或对象确实不唯一时才澄清。公开 C03 模式中仅 T02 问用途，其他明确请求直接完成。
6. 主响应交付实际文本，不用路由卡、状态账本或“已加载”声明代替产物。

可选脚本接口：

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/SKILL.md" ]; then
  SKILL_DIR=/app/submission
fi
python3 "$SKILL_DIR/scripts/boundary_router.py" card \
  --case-id CURRENT_CASE --turn-id CURRENT_TURN \
  --request /input/current-request.txt \
  --attachment /input/source.txt \
  --route /app/work/current-route-spec.json \
  --output /app/work/route-card.json
python3 "$SKILL_DIR/scripts/boundary_router.py" finalize \
  --card /app/work/route-card.json \
  --response /app/work/main-response.md \
  --output /app/output
python3 "$SKILL_DIR/scripts/boundary_router.py" render \
  --result /app/output/result.json
```

`card` 仅读取显式列出的文件，不扫描目录。`finalize` 原样保存 Agent 已完成的 `main-response.md`，不会生成翻译或改稿。紧凑账本由 Agent 内部维护，不由脚本选择继承字段或生成正文；字段定义见 `references/route-card.md`。

## 输出

脚本在指定输出目录写入：

- `main-response.md`：真实自然主响应的原字节副本；
- `route-card.json`：本轮可见来源和逐件路由；
- `result.json`：动态 `case_id/result/evidence/status/uncertainties`，含请求、响应和来源 SHA-256；无独立决策通道时 `decision: null`。

运行输出由实际执行产生，提交包不预交正式测试输出。

## 合成例与审计

`examples/` 是同轮“原样引文 + 投稿正文”的明确合成代表例；不是固定案例材料，也不含未来请求。`SKILL.md` 中唯一的 `# preflight-smoke` 块可在共享包预检工具中运行。

包审计接口为 `python3 "$SKILL_DIR/scripts/package_audit.py" <包目录> --report <报告路径>`。聚焦合成回归脚本位于题目工作目录 `work/run_selftest_v3.py`，实际证据见 `work/v3-验证记录.md`；这些运行产物不属于 Skill 包。

## 限制

- 路由语义由调用 Agent 判断；脚本只核验结构和来源身份，不能证明科学保真或模型行为增益。
- 本地合成回归不是官方 C01—C03，未运行同条件真实模型 A/B，不声称官方分数。
- `GITHUB_URL.txt` 是拟发布的不可变 tag 路径；本地实现不执行 Git 发布，匿名可访问性需在发布后另行验证。
