# P01 公开开发材料运行记录

## 官方 P01 状态

公开下载的 `public-manifest.json` 只列出 C01–C03 的 `input.json`、共用任务说明和输出要求；目录中没有题面声明的 `P01_公开开发案例.docx`。因此本次没有官方 P01 的实稿输入、输出或分数，不能伪造该运行记录。

平台声明哈希：`a82d8c8c997433c4412b75629ae0f5e670176261899b09e1a215f74537dc939f`。

## 替代 smoke test（明确不是官方 P01）

为验证同一 Skill 的加载、抽取、改写、核对与失败处理，构建了一个自建合成教育学期刊稿案例，案例 ID 为 `P01-SYNTHETIC`，含 E01–E09。该案例仅用于软件回归，不是平台材料，也不作为固定案例答案提交。

- 输入 Word SHA-256：`416fad4fe5bbbe51a78663b481a1cee894f2668cb77b89482a8b2d95cea1819c`
- case JSON SHA-256：`d732187956c7306fa9cc4fa015606302dbde115140c0fc857b17a911744dc781`
- config SHA-256：`4476a82e72bb8fe46f93283a1ca781946857e2460ea5320fb00fcc3053b0b27e`
- 环境：Python 3.13.13；Skill 1.3.0；无网络；无第三方运行依赖
- 命令：

```bash
python3 scripts/extract_targets.py case.json --work work --out output
python3 scripts/build_result.py --work work --out output
```

- 结果：9 个目标全部交付，34 条详细保真记录、9 条逐目标保真摘要，0 错误、0 未解释警告；重复数字压缩由 `deleted (repeat)` 记录解释，最终状态为 `success`。
- 异常路径：锁定文本丢失、数字改变、目标缺失、Word 缺失均按预期失败或标记为 `unable_to_determine`。
- 编号变体：裸编号、中文括号和批注编号通过；要求表中的编号范围未误判。
- 三类聚焦案例：C01-like、C02-like、C03-like 各 8 目标，均成功交付；验证了方案状态、性状方向、种子质量例外、零模型、机制未验证、自述与互动序列、构造示例和外推边界。
- 需求读取：`task.md`、共用任务、共用输出要求和 `output_contract` 均进入 `targets.json`；真正待复核仍返回 `partial`。
- AI-pattern 案例：8 目标全部成功，模式码与受保护语义同时通过；覆盖虚假对比、收尾、三段式、限定词、权威、防御性免责、必要限制、中文动词和被动句。
- 产物：本次按 Harbor 约定不提交合成案例的正式测试输出；此处仅保留可复现运行记录与哈希。
