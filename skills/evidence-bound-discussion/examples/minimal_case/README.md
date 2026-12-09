# Minimal synthetic input

This case exists to exercise path/contract discovery and source-ID extraction. It contains no prewritten discussion, expected answer or result file.

From the Skill root:

```bash
python3 scripts/discussion_tool.py discover examples/minimal_case/case.json \
  --input-root examples/minimal_case \
  --work /tmp/evidence-discussion-work \
  --out /tmp/evidence-discussion-output
```

Read the generated context, then have a model/author create `discussion.md` and `registry.json` in the work directory. Continue with the `register` and `check` commands in the main README. All names, counts and tasks are synthetic and must not be reused as facts in another case.
