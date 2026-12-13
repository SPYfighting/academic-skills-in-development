# v3 假设卡：目标主题驱动的整册字体/颜色一致性规范化

- 日期：2026-12-13；challenge：`ppt-710fbc72`。
- 回滚基线：完整复制 `outputs/v1/submission` 到 `outputs/v3/submission`；v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，tag `slide-template-layout-adapter-v1.0.0`。
- 已知平台结果：v1 attempt `158524` = **71.6667/100**，当前冠军；v2 attempt `159332` = **63.3333/100**，回退 **8.3334**。没有官方分项摘要，不声称知道官方扣分原因。
- v2 处置：不沿用其复杂对象 XML/OPC 改动；v3 的布局映射、复杂对象复制、原生图片比例和渲染器保持 v1 实现。

## 唯一变量

仅在 v1 真实 `slide→layout→master` 与 placeholder `idx/type` 映射之上，对可安全识别的文本 placeholder/普通文本框做目标主题驱动的字体家族、字号和颜色规范化：清除源稿直接字体/颜色/字号，让真实 placeholder 走目标 layout/master 继承；普通文本框仅在目标 master `otherStyle` 与 theme 可确认时走该继承。源段落及 run 的上标/下标、粗体、斜体、下划线、删除线等局部语义属性原样保留。

符号字体、非实心文字填充、内部链接目标或文本框继承环境无法安全确认时，保留相应源格式/行为边界并写显式 local exception；不强行猜测。文本、数字、图片字节和备注不变，不生成新叙事。

## 可检验假设与完成判据

1. 六页合成源稿含冲突的源字体/颜色，以及上标、下标、粗体、斜体、下划线和符号字体例外；适配后每页仍绑定真实目标 layout/master，安全文本不再携带源直接字体/颜色/字号，目标 layout 的字体/颜色设置保持有效。
2. 保存并重开后，局部语义签名与源稿一致；例外逐项记录，符号字体等未被误清除。
3. 六页段落多重集、数字/单位 token、图片 SHA-256 和逐页备注保持一致；真实 LibreOffice PDF/6 PNG 成功并逐页查看封面至末页。
4. 注入残留直接字体格式时，主题规范化 QA 必须失败并清理接受态 PPTX；原生图片比例反例继续失败。
5. `map_deck.py`、`render_deck.py` 与 v1 字节一致；`contain`、图片 QA、复杂对象 `clone_related_shape` 函数保持不变。共享 preflight `--smoke` 输出 `work/preflight-v3.json`，当前 trace `work/traces/v3.jsonl` 通过 CLI validate。

只验证本地合成行为，不预测官方分数或提升幅度。

## 风险与回滚

- 风险：PowerPoint 的主题继承可能受占位符层级、脚本字体和渲染器差异影响；因此结构检查只证明直接格式清除和继承链，不声称所有有效字体都能由 `python-pptx` 计算。
- 风险：保留符号字体/非实心填充意味着整册并非绝对单一字体/颜色；必须作为显式例外披露，不能隐藏。
- 风险：复制段落 XML 以保留局部语义时，外部链接需重绑，内部链接不猜测目标并记录例外；文本字符仍须通过既有内容校验。
- 回滚条件：布局/placeholder 映射变化、语义格式丢失、内容/数字/备注变化、原生比例回归、复杂对象算法变化、真实渲染失败或例外未记录。
- 回滚目标：重新以 **v1 `outputs/v1/submission`（commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`）** 完整替换 v3；本轮不 Git、不平台提交、不多轮审核。
