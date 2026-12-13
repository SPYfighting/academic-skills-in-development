# Synthetic examples

`make_paper.py` creates a two-page synthetic research PDF and its real synthetic Figure 1 PNG; `make_template.py` creates an editable synthetic template. `case.example.json`, `deck_plan.example.json`, and `edit.example.json` demonstrate the evidence-card, non-blocking four-section `paper_coverage`, and local-edit interfaces. These are implementation fixtures only—not official cases, whiteboards, source-paper answers, or pre-generated runtime outputs.

Example generation:

```bash
python3 examples/make_paper.py /tmp/evidence-example/input
python3 examples/make_template.py /tmp/evidence-example/input/template.pptx
```

Copy the example case/plan into the same test fixture and follow `SKILL.md`. The example plan references `figure1.png`; validation resolves it only inside the actual input directory.
