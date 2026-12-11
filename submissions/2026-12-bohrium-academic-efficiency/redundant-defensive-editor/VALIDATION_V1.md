# v1.0.1 发布验证

- 对象：`outputs/v1/submission/` 与权威仓库 `skills/redundant-defensive-editor/`。
- 审核：reviewer-a `t100` pass；reviewer-b `t108` pass。
- 包体：9 个 UTF-8 文本文件，52,520 bytes，最大单文件 33,309 bytes；无 AppleDouble、`__pycache__`、pyc、符号链接、凭据或个人绝对路径。
- 包汇总 SHA-256：`68d332aa976fc84033d4efb7b3ebe257ae83013323eef7b8138a66e930170d6d`。
- 发布前新鲜验证：selftest 23/23；独立套件 12/12；包审计 0 error。
- 真实 trace：`work/traces/v1-agent.jsonl`，34/34 usable，`valid=true`。
- 说明：`work/traces/v1.jsonl` 为合成自检日志，48 事件、usable=0、valid=false，不用于正式提交。

匿名 HTTP 200、dry-run 与正式提交结果在完成后追加。
