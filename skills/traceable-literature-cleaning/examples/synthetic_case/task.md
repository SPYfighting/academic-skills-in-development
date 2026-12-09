# 最小合成案例（非正式测试）

清洗 `case.json` 中的抽取记录。`case_rules.json` 明确指定 concentration → g/L、density → g/cm^3。保留原始行身份、原始数值与来源；区分重复抽取和独立实验；未知单位、缺值与冲突不得猜值。

输出必须包含 `cleaned.csv`、`analysis_ready.csv`、`changes.csv`、`review.csv` 和符合 `case.json.output_contract` 的 `result.json`。所有 DOI 与数值均为合成示意，不对应真实论文。
