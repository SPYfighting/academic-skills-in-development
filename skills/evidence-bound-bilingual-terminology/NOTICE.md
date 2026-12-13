# NOTICE

## 原创与参考边界

本包的 `scripts/terminology.py`、`scripts/qa.py`、文档、字段组织和案例数据为本任务原创实现，未复制第三方代码。实现仅借鉴下列项目的抽象思路：

1. **PyOBO** — https://github.com/cthoyt/pyobo  
   固定参考 commit：`76dbaf854ce8a1c239033bb3ee8486488c78eea0`；许可证：MIT。  
   借鉴：规范标识、别名和来源映射的抽象思路。未复制代码，未引入 PyOBO 依赖，未集成本体数据。
2. 内部参考 **literature-screening-ranking** — 固定 commit `504104b7cb0aefa69130a31c665c4487cc03e085`；许可证：MIT。  
   借鉴：证据状态、运行日志和显式限制的流程组织。未复制代码或文献筛选答案。

## 文献短引

`input.json`、`sources.json` 和 `evidence.json` 含以下论文的少量逐字短引，仅用于术语定义与定位核验；论文正文、图和补充材料未随包再分发。版权和相关论文权利归原作者/出版方：

- Haghverdi et al. (2018), DOI 10.1038/nbt.4091.
- Stuart et al. (2019), DOI 10.1016/j.cell.2019.05.031.
- Kiselev et al. (2017), DOI 10.1038/nmeth.4236.
- Aran et al. (2019), DOI 10.1038/s41590-018-0276-y.
- 潘多等 (2021), DOI 10.7507/1001-5515.202104073.

这些短引不是代码或文档的 MIT 授权对象。使用本包时请遵守来源网站和论文的适用条款。

## 案例性质

根目录 C02 为真实文献阅读后的初始积累；C01/C03 的旧表和请求是为验证审核和维护流程而明确标注的自建材料，不是主办方未获得的固定模拟材料。v2 的 C03 公开输入不预写 outcome/merges/revisions；Agent 阅读后独立形成 maintenance curation，首次 raw 后再复核修订，过程快照和阅读记录保存在任务工作区。`examples/smoke-input.json` 仅测试安装和运行，不计入积累成果。
