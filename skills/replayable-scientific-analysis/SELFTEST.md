# Self-test record

All checks below were run locally on 2026-12-08 with Python 3.9 and the dependencies in `requirements.txt`.

## Official baseline

| Version | Attempt | Score |
|---|---|---|
| v1 | 150518 | 72/100 |
| v2 | 150670 | 69.3333/100 |
| v3 | 150914 | 72.6667/100 |
| v4 | 151068 | 77/100 |

## v5 validation

| Check | Result |
|---|---|
| Automated tests | 5/5 passed, including compiler + answer + contract path + repair loop |
| Synthetic SQLite + correlation + regression + SQL | repair loop passed on iteration 1 |
| UCI Concrete representative regression | repair loop passed on iteration 1 |
| UCI Iris representative group comparison | repair loop passed on iteration 1 |
| UCI Wine representative group comparison | repair loop passed on iteration 1 |
| Data dictionary extraction | Markdown field/type/unit/description parsed |
| Pairwise comparison | three-group draft produced Tukey pairwise results |
| Answer-first | empty agent answer replaced by computed answer with source label |
| Contract paths | expected export paths created and contract fields updated |
| Full recomputation | descriptive/group/correlation/regression/SQL checks passed |

## Synthetic workflow A/B

This is a workflow comparison on synthetic data, not a model-agent A/B.

| Metric | Minimal baseline | v5 Skill |
|---|---|---|
| Artifacts | 2 | 4 |
| Contract fields filled | 0/3 | 3/3 |
| QA checks | 0 | 19 |
| QA status | n/a | passed |

Reproduce:

```bash
python3 -B -m unittest discover -s tests -v
python3 -B benchmarks/workflow_ab.py
```

These are local structural, numerical, and workflow checks, not official Harbor scores.
