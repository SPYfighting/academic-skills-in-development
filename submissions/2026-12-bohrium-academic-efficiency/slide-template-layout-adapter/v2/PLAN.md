# v2 假设卡：学术 PPT 模板与格式适配

- 日期：2026-12-13；challenge：`ppt-710fbc72`。
- 基线：`outputs/v1/submission`，v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`，tag `slide-template-layout-adapter-v1.0.0`。
- 已知平台结果：attempt `158524`，**71.6667**；没有分项摘要。官方扣分原因未知，不作推断。

## 唯一变量

在真实 `slide→layout→master`、placeholder `idx/type` 映射不变的前提下，显式保留并核验非 placeholder 复杂对象的 XML 与关系。实现范围收敛到本轮实际合成的一种真实柱状 chart：保存重开后，chart XML SHA-256、chart 直接关系及嵌入工作簿字节 SHA-256 必须一致；复制失败或核验不一致只能 `partial` 并记录，不以图片/文字替代。OLE、SmartArt、媒体、动画和未遇到的 chart 变体不声称无损。

## 可检验假设与验证

1. 含真实 chart 的六页合成源稿：六页继承链、placeholder、文本/备注/图片 hash、原生宽高比均保持；chart 仍为可编辑 chart，XML/关系/工作簿核验一致。
2. 正向六页真实 LibreOffice PDF/PNG 渲染，并打开 chart 页及其余页面检查。
3. 反例注入 chart 复制故障：保留其余六页可编辑交付，chart 明确 `partial`，结果 `partial`，不得静默成功或伪造替代图。
4. 既有原生宽高比超差和 wrong idx/type + 陈旧稿清理回归继续通过。

只记录本地合成样例结果，不预测官方分数或提升幅度。

## 风险与回滚

- 风险：OPC part 名冲突、外部链接、签名/加密 OLE、SmartArt/媒体关系可能超出当前库能力；不扩展成通用对象复制框架。
- 风险：chart 指纹一致只证明本轮 XML 与直接关系目标字节一致，不证明 PowerPoint 与 LibreOffice 渲染完全一致，也不覆盖动画时序。
- 回滚条件：真实 chart 不能重开、XML/关系脱钩、复杂对象失败被标成功、母版映射/原生比例/六页清理回归。
- 回滚目标：完整恢复 **v1 `outputs/v1/submission`（commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`）**；本轮不 Git、不平台提交。
