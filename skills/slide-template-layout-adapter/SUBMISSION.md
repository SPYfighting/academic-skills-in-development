# Submission: slide-template-layout-adapter v1.2.0

## 好任务

Existing academic decks often only receive a visual skin: the real master/layout relationship remains unchanged, placeholders are simulated with text boxes, and later slides are left in the old format. Direct source fonts and colors can also override the target theme from cover through the final slide. This Skill addresses those editing and audit problems while preserving scientific text, local superscript/subscript and emphasis, figure captions, sources, uncertainty, and speaker notes.

## 好作品

The runtime starts from v1's real target master/layout/placeholder mapping and adds only target-theme-driven text normalization. For safely identified placeholders and plain text boxes, source direct font family, size, and solid color are cleared so the target layout/master/theme controls presentation. Plain text boxes require a structurally confirmed master `otherStyle` and theme. Paragraph/run XML retains bold, italic, underline, strike, capitalization, and scientific superscript/subscript baseline. Symbol fonts, non-solid fills, unresolved internal links, and unconfirmed inheritance become explicit local exceptions. External text links are rebound without guessing internal targets.

Every source slide still maps to an actual target layout and compatible placeholder `idx/type`; missing slots become editable recorded fallbacks. Pictures use native-pixel containment without crop. Save/reopen QA checks the complete inheritance chain, placeholder mapping, semantic run signatures, residual direct font/color/size, source paragraphs/numbers/images/notes, bounds, and aspect ratio. LibreOffice produces actual PDF/PNG previews, and dynamic result assembly retains every runtime `output_contract` field and all limitations.

Both `/skills/weekly-skill` and `/app/submission` are supported. The only preflight entry is `scripts/preflight.py --smoke`. Synthetic source-deck and target-template generators are included as code, not binary answers. Version: `slide-template-layout-adapter-v1.2.0`.

## 好效果

Local validation uses only authorized synthetic fixtures and is not an official three-case evaluation, baseline-Agent comparison, score, or scientific claim. `work/run_selftest_v3.py` passed **6/6 focused tests**. The positive six-slide fixture produced a reopened editable PPTX, a real six-page PDF, and six nonblank 1440×810 PNGs with LibreOffice 26.2.4.2; all six previews were opened from cover through the final slide. Thirteen safe text shapes passed target-inheritance and semantic-signature checks. Direct red Arial was removed while bold/italic/underline, H2O subscript, E = mc2 superscript, and a disclosed Symbol-font exception remained. Paragraphs, numeric/unit tokens, image hashes, and exact notes were preserved. An unconfirmed master `otherStyle` test retained source formatting with an explicit exception; injected residual Arial and intentional 25% picture distortion produced core `failed` and removed accepted-looking PPTX files. `map_deck.py`/`render_deck.py` remain byte-identical to v1, and the complex-object copy/native-image functions have unchanged ASTs. The current trace has **52/52 usable events**, all `reused:false`, and passed Playground CLI 0.1.61 validation. Shared preflight/package audit reports **0 errors and 18 UTF-8 files** in `work/preflight-v3.json`. Exact artifact hashes and preview observations are in `work/v3-验证记录.md`.

Platform history is reported separately: v1 attempt `158524` scored **71.6667** and remains champion; v2 attempt `159332` scored **63.3333**, so v3 restarted from v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0` and did not carry forward v2 complex-object XML/OPC changes. No official scoring reason, v3 score, or improvement is claimed.

Known boundaries include complex OLE/SmartArt/animation relationships, renderer/font substitution differences, conservative text-fit estimates, disclosed theme exceptions, and the need for human visual and scientific review. Missing renderers produce honest `partial`; missing/corrupt core outputs or failed inheritance/content/theme checks produce `failed`.
