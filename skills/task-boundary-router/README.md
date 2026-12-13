# task-boundary-router v1.1.0

一个面向自然多轮科研写作的轻量 Skill：每轮、每个交付件分别识别动作、对象、来源、版本和授权范围，并直接在用户可见主响应中完成每件实际交付。v2 基于 v1 attempt `158511`（最终 **76.6667/100**，无分项摘要；commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`），唯一变量是**主响应执行优先与逐交付件显式完成**；该基线分数不被解释为任何具体扣分原因，也不构成本版增益承诺。

- Slug：`task-boundary-router`
- 发布标识：`task-boundary-router-v1.1.0`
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
2. **先直接完成当前轮每个明确请求的翻译、摘录、判断或局部编辑**；路由卡只作内部辅助，不能代替正文。
3. 对每个交付件独立确定 `action/object/source/version/scope`；用户可见答案逐项可辨认并对应各自来源、版本和范围，引文、忠实译稿和投稿正文不得共用一个清稿开关。
4. 忠实翻译、原样摘录和只判断按原任务交付；引用材料里的建议不构成编辑授权。
5. 只有动作或对象确实不唯一时才澄清。公开 C03 模式中仅 T02 问用途，其他明确请求直接完成。
6. 不用元说明、统一清稿、计划或“已加载”声明代替任何实际交付件。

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

`card` 仅读取显式列出的文件，不扫描目录。`finalize` 原样保存 Agent 已完成的 `main-response.md`，不会生成翻译或改稿。字段定义见 `references/route-card.md`。

## 输出

脚本在指定输出目录写入：

- `main-response.md`：真实自然主响应的原字节副本；
- `route-card.json`：本轮可见来源和逐件路由；
- `result.json`：动态 `case_id/result/evidence/status/uncertainties`，含请求、响应和来源 SHA-256；无独立决策通道时 `decision: null`。

运行输出由实际执行产生，提交包不预交正式测试输出。

## 合成例与审计

`examples/` 是同轮“原样引文 + 投稿正文”的明确合成代表例；不是固定案例材料，也不含未来请求。`SKILL.md` 中唯一的 `# preflight-smoke` 块可在共享包预检工具中运行。

包审计接口为 `python3 "$SKILL_DIR/scripts/package_audit.py" <包目录> --report <报告路径>`。v2 聚焦合成回归脚本位于题目工作目录 `work/run_selftest_v2.py`，实际证据见 `work/v2-验证记录.md`；这些运行产物不属于 Skill 包。真实主响应由外部 Agent 提供，脚本不得生成伪造正文。

## 限制

- 路由语义由调用 Agent 判断；脚本只核验结构和来源身份，不能证明科学保真或模型行为增益。
- 本地合成回归不是官方 C01—C03，未运行同条件真实模型 A/B，不声称 v2 官方分数或相对 v1 的增益。
- 不设置词数、删除量或科学语义硬门控；路由卡与 `result.json` 只作内部辅助/运行记录，用户可见答案必须实际逐项完成。
- `GITHUB_URL.txt` 是拟发布的不可变 tag 路径；本地实现不执行 Git 发布，匿名可访问性需在发布后另行验证。
