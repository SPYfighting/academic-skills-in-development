# NOTICE

## 本作品

Traceable Literature Cleaning v2.0.0 的 Python 代码、规则、文档与合成输入示例为本题独立实现，采用本目录 MIT `LICENSE`。未复制下列项目的源代码、单位数据库或测试答案；运行输出不随包提供。

## 实际检索与阅读的开源参考

检索/读取日期：2026-12-09。版本和 commit 只描述实际查阅的参考版本，不表示它们是本作品运行依赖。

### OpenRefine 3.10.1

- 项目：https://github.com/OpenRefine/OpenRefine
- 实际读取发布 API：https://api.github.com/repos/OpenRefine/OpenRefine/releases/latest （读取时 latest 为 3.10.1）
- tag/commit：https://api.github.com/repos/OpenRefine/OpenRefine/git/ref/tags/3.10.1 ，commit `bde8a36dc188f7846aeafc2910969e7d0fbc8e7c`
- 文档：https://openrefine.org/docs/manual/transforming 和 https://openrefine.org/docs/manual/exploring#duplicates
- 许可证：https://raw.githubusercontent.com/OpenRefine/OpenRefine/3.10.1/LICENSE.txt ，BSD 3-Clause（Google, Inc. 与 OpenRefine contributors）
- 借鉴边界：借鉴“ messy data 转换、显式操作历史、按列子集识别重复”的方法思想。本作品未复用 Java/GREL 代码，也不模拟其通用交互式聚类；科学行身份和实验上下文规则由本作品另行实现。

### Pint 0.26.2

- 项目：https://github.com/hgrecco/pint
- 文档：https://pint.readthedocs.io/en/0.26.2/getting/overview.html （确认 physical quantity、前缀/单位定义与可扩展 registry 设计）
- tag 对象：https://api.github.com/repos/hgrecco/pint/git/ref/tags/0.26.2 ，annotated tag `adbd4ceb68a719c0c1b39e0871c4b12d4b2d13fd`
- tag 对应 commit：https://api.github.com/repos/hgrecco/pint/git/tags/adbd4ceb68a719c0c1b39e0871c4b12d4b2d13fd ，commit `af817a6094fbc40005fadd7bcc59b138dbff233e`
- 许可证：https://raw.githubusercontent.com/hgrecco/pint/0.26.2/LICENSE ，BSD 3-Clause（Hernan E. Grecco and contributors）
- 借鉴边界：借鉴“单位 = 数值 + 单位、可扩展定义、量纲一致后转换”的抽象。本作品未复制 Pint 的单位定义文件或解析器；默认小型单位表为本题自行列出，以 Decimal 和显式公式实现，以避免运行依赖并保留原字面量。

### pandas 3.1.2

- 项目：https://github.com/pandas-dev/pandas
- 文档：https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.duplicated.html （`subset` 选择重复判定列，`keep` 控制保留项）
- tag 对象：https://api.github.com/repos/pandas-dev/pandas/git/ref/tags/v3.1.2 ，annotated tag `fa0ed0ef95c0f1b791606a7af5caca0f35eaa1b9`
- tag 对应 commit：https://api.github.com/repos/pandas-dev/pandas/git/tags/fa0ed0ef95c0f1b791606a7af5caca0f35eaa1b9 ，commit `c00460c6f8607524c07f0b506fb232256e1dded2`
- 许可证：https://raw.githubusercontent.com/pandas-dev/pandas/v3.1.2/LICENSE ，BSD 3-Clause（相应版权人及开源贡献者）
- 借鉴边界：借鉴“按解释性列子集判重、保留首项”的表格语义。本作品没有复制 pandas 实现，也不使用 `drop_duplicates` 直接处理科学记录；其默认行级重复无法区分独立重复实验，因此增加来源行身份和上下文约束。

## 数据与商标

合成 DOI、物质记录和数值仅用于接口验证，不对应真实论文，不是正式案例或白板。OpenRefine、Pint、pandas 名称归各自项目/权利人所有；此处仅为来源与方法比较，不表示其认可本作品。
