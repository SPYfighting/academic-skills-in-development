# SUBMISSION

## 好任务

本 Skill 面向“科研图稿按技术规范导出并检查真实文件”：输入为技术要求 JSON 与提供 `make_figure()` 的 matplotlib 脚本，输出为指定 TIFF/PDF/EPS、`preflight.json` 和满足案例契约的 `result.json`。它解决预览正常但导出后尺寸、DPI、色彩、压缩、字体、透明度、线宽或文件大小不符合要求，以及预检报告虚假通过的问题。 Skill 不新增科学数据、不重新设计科研内容，也不通过修改元数据冒充真实质量。

## 好作品

`export_artwork.py` 负责固定调用签名、加载作图脚本、应用技术设置、原生导出并触发独立预检；`scripts/preflight.py` 分别读取 TIFF/PDF/EPS 的真实结构，可选调用 Pillow、PyMuPDF 或 Ghostscript 渲染；`scripts/build_result.py` 合并动态 `output_contract`；`scripts/package_qa.py` 审计文本包。`references/measurement-rules.md` 明确每项实测方法与真实性边界；`examples/` 仅含合作图脚本与需求示例。

## 好效果

本轮执行 `work/run_selftest.py`，10 项本地合成测试全部通过：TIFF 正向、PDF 正向、EPS 正向、TIFF RGBA 边界、文件大小超限、缺少 `make_figure()`、EPS 渲染器缺失时的诚实失败、动态结果字段、提交包审计与二进制拒收。正例均生成真实 TIFF/PDF/EPS、`preflight.json` 与 `result.json`；PDF 通过 PyMuPDF 实际渲染，TIFF 通过 Pillow 实际解码/预览，EPS 在无 Ghostscript 时不谎称渲染通过。trace 52 个事件均可用并通过 `playground trace validate`；提交包审计为 16 个 UTF-8 文本文件、大小低于 2 MB、0 错误。

上述结果只证明本地实现行为，不是官方隐藏案例、外部软件全面兼容或平台分数。官方工具清单、复杂 CMYK/压缩/字体案例与视觉完整性仍需平台运行时验证。
