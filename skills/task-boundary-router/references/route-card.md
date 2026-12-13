# 路由卡字段与最小用法

路由卡是 Agent 对**当前轮**的轻量内部记录，不是主响应，也不是自动语义判别器。脚本只计算文件哈希、解析 Agent 已填写的路由并核对来源身份。

## 1. 可见来源

`card` 只读取以下显式输入：

- `--request`：当前自然请求，一个文件；
- `--attachment`：本轮附件，可重复；
- `--history-source`：同例历史中已经可见、当前确实需要回用的材料，可重复；
- `--route`：Agent 编写的交付件路由。

脚本不扫描案例目录，不读取请求清单，不寻找未来附件。默认来源 ID 为 `current:<文件名>` 或 `history:<文件名>`；同名来源用 `ID=PATH` 显式区分。`current-request` 指向当前请求本身，可用于用户直接在请求中贴出的文本。

## 2. 每个交付件分别填写

```json
{
  "deliverables": [
    {
      "id": "A",
      "action": "faithful_translate",
      "object": "P02",
      "source": {"id": "current:source.txt"},
      "version": "initial-source",
      "scope": "P02 only; all content and judgments",
      "purpose": "coauthor meaning check",
      "basis": "current request explicitly assigns this use"
    }
  ],
  "status": "success",
  "uncertainties": [],
  "notes": []
}
```

必填的是每个交付件的 `id/action/object/source/version/scope`。动作字符串不设封闭枚举，也不由关键词自动决定；常见值包括 `exact_excerpt`、`faithful_translate`、`judge`、`explain`、`edit`、`draft`、`clarify`。`purpose` 与 `basis` 是可选的简短审计线索。

`source` 可只写可见来源 ID，`card` 会补入路径和实际 SHA-256；若同时提供哈希，不匹配会报 `SOURCE_HASH_MISMATCH`。这一检查只防止来源身份误配，不判断科学内容或文风。

## 3. 跨轮紧凑状态继承账本

账本与路由卡一样是 Agent 的内部辅助，不进入自然主响应，也不是新增的 `decision/action/reason` 通道。同一案例内按稳定交付件或对象保存一条紧凑记录；案例切换时清空。只在实际完成后登记，不为计划、未来请求或仅路由未交付的项目建档。

```json
{
  "case_id": "CURRENT_CASE",
  "entries": {
    "P02#A": {
      "action": "faithful_translate",
      "source": {"id": "history:source.txt", "sha256": "ACTUAL_SOURCE_SHA256"},
      "version": "initial-source",
      "scope": "P02 only; complete contents and judgments",
      "completed_turn": "T03"
    }
  }
}
```

`action/source/version/scope` 必须来自实际完成时使用的路由，不是预期动作。继续同一交付件时，当前请求明确改变的字段才覆盖，未改变字段继承；显式命名最初源或编辑新版源才允许切换。新版切换应同时更新实际来源 ID、来源哈希和版本，不能保留旧源身份。仅出现附件、历史上做过清稿或同轮 sibling 的动作，都不构成自动切换。

账本不创造授权，不把多个用途压成一个用途，也不把旧编辑范围扩展到新对象。C03 T01 的 A/B 分开记录；T02 保留两件历史但只澄清用途，不伪造其中一件已完成；T03 显式回到最初源；T04 显式改用当前新版附件。现有 `card/finalize` 不解析账本，也不据此生成正文；它们仍只核验显式来源身份并汇总实际响应。

## 4. 澄清与状态

- 请求明确时直接交付，状态通常为 `success`，`uncertainties` 为空。
- 动作或对象确实不唯一时，主响应写真正的澄清问题；路由动作用 `clarify`，状态可用 `partial`，并在 `uncertainties` 写明唯一待决项。
- 材料缺失或失败不得编造正文；保存实际部分响应，状态用 `partial` 或 `failed` 并说明限制。
- 无独立决策通道时，输出中的 `decision` 固定为 `null`，不另造 `action/reason` 元数据通道。

## 5. 真实主响应

`finalize --response` 接收 Agent 首次完成的自然主响应。工具原字节保存为 `main-response.md`，放入 `result.text`，并生成请求、路由、响应和来源哈希。它不会翻译、清稿、补写引文或从路由标签生成正文。最终回复应交付该真实文本，而不是只交路由卡。
