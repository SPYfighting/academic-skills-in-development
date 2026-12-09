# Replayable scientific analysis

An Agent Skill for multi-step research data analysis with explicit cleaning, statistical checks, figures, reports, and output-contract backfill.

## Install

Copy this directory to an Agent Skills location, or load it directly. Keep `scripts/` and `references/` next to `SKILL.md`.

## Use

```bash
python3 -B scripts/discover.py --input /input --work /app/work
python3 -B scripts/compile_task.py --input /input --work /app/work
# Review requirements/data dictionary/draft and save the confirmed plan as analysis_plan.json
python3 -B scripts/planlint.py --input /input --work /app/work --plan /app/work/analysis_plan.json
python3 -B scripts/run.py --input /input --work /app/work --output /app/output --plan /app/work/analysis_plan.json
python3 -B scripts/repair_loop.py --input /input --work /app/work --output /app/output --plan /app/work/analysis_plan.json --max-iterations 2
```

The hidden case supplies the task and data. The Skill supplies a repeatable execution and evidence structure.

## Dependencies

Python 3.9+. The full workflow uses pandas, NumPy, SciPy, statsmodels, and matplotlib. Discovery and contract checks use the standard library. See `requirements.txt`.

## v5 focus

v5 adds requirement compilation, structured data dictionaries, answer-first reporting, contract path compliance, bounded repair loops, and full numerical recomputation. The v4 statistical core remains unchanged.

## v4 focus

v4 adds a review-required draft plan, normalized contract aliases, and neutral computed report summaries. It keeps the v3 statistical scope unchanged.

## v3 focus

v3 returns to the v1 baseline and adds only low-risk hardening: conservative hybrid contract handling, advisory requirement evidence, richer discovery templates, plan preflight, and concise report interpretation. It does not add classification or join defaults.

## Minimal example

`examples/minimal_case/` contains synthetic CSV data, a case contract, a task, and a plan. It is an interface example, not an organizer case or prepared answer.

## Limits

The runner implements common tabular analyses. A task that requires a specialized model, causal design, or domain-specific transformation needs an explicit Agent-authored extension and the same evidence rules. Structural validation does not replace scientific review.
