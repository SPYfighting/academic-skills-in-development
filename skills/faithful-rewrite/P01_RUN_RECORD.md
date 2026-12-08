# P01 公开开发材料运行记录

## 官方 P01 状态

公开下载的 `public-manifest.json` 只列出 C01–C03 的 `input.json`、共用任务说明和输出要求；目录中没有题面声明的 `P01_公开开发案例.docx`。因此本次没有官方 P01 的实稿输入、输出或分数，不能伪造该运行记录。

平台声明哈希：`a82d8c8c997433c4412b75629ae0f5e670176261899b09e1a215f74537dc939f`。

## 替代 smoke test（明确不是官方 P01）

为验证同一 Skill 的加载、抽取、改写、核对与失败处理，构建了一个自建合成教育学期刊稿案例，案例 ID 为 `P01-SYNTHETIC`，含 E01–E09。该案例仅用于软件回归，不是平台材料，也不作为固定案例答案提交。

- 输入 Word SHA-256：`4ef0652f9a7df849f763b446b5fbe8ed5069b9ecf7ed83dc1173e99e77d67d7d`
- case JSON SHA-256：`a7bc4e2d89456d032d1aa9fde69959417cef1da43cce9309e0223057b04e7657`
- config SHA-256：`e2d16fee55c4b9675de65bf35aca120d96feac58a77196b9ecbf1735f49aaff4`
- 环境：Python 3.13.13；Skill 1.0.0；无网络；无第三方运行依赖
- 命令：

```bash
python3 scripts/extract_targets.py case.json --work work --out output
python3 scripts/build_result.py --work work --out output
```

- 结果：9 个目标全部交付，34 条保真记录，0 个自动检查错误；1 个重复数字压缩警告已记录原因。
- 异常路径：锁定文本丢失、数字改变、目标缺失、Word 缺失均按预期失败或标记为 `unable_to_determine`。
- 产物：本次按 Harbor 约定不提交合成案例的正式测试输出；此处仅保留可复现运行记录与哈希。
