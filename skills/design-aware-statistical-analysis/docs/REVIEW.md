# 评审说明

- 题目：`challenge-c0e1e220` / `ARMI:2611.000144v1`。
- 方法：真实任务/契约逐行编译 → Agent 证据化设计计划与逐项绑定 → 哈希门控预检 → SciPy/statsmodels 计算 → 独立数值与契约 QA → 有边界的解释。
- 基线与回退：v1 `152499`=69.3333；v2 `152665`=70.0，为冠军；v3 `153159`=69.6667，回退 0.3333。v4 只从 v2 复制，不继承 v3 解释卡；Harbor 无分项，未把回退武断归因于某个实现细节。
- 单变量：v4 只为 completed paired-long paired-t 新增独立数值复核/QA。重建 subject-condition 配对并检查 n、t、df、p、after−before 均值及 CI、Cohen dz 和方向；不改统计执行/公式、预检门控、设计/单位/配对原则或解释文本。
- 评分对应：结果可核验性由 paired-long 独立回算及真实篡改检出支撑；既有任务追踪、契约、质量台账、效应量与区间、异常降级保持 v2 原样。
- 实测：v2 的 9+5 单测与 7 类场景全部通过；新增 5 项 paired-long 正负测试通过，统计量/p/CI/方向篡改均被检出。v2/v4 同输入 15 个分析、508 项精确比较 0 失败；本地非官方 UCI 36 项独立回算全通过，Wine 因无单位诚实 `partial`。
- 边界：未运行平台固定案例，未平台提交；新 QA 只覆盖 completed paired-long paired-t，不能判断科学设计或条件标签是否选错。Fisher exact 仅支持 2×2，更大稀疏表明确标记近似限制。
- 版本：候选 tag 链接为 `statistical-inference-v4.0.0`。因禁止 git 操作未推送、未匿名验证，不声称已有 v4 分数；配额仍按 3/5，保留最后 1 次。

![方法流程](example.svg)
