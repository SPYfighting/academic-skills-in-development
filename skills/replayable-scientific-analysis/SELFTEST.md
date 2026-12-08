# Self-test record

All checks below were run locally on 2026-12-08 with Python 3.9 and the dependencies in `requirements.txt`.

## Official baseline

| Version | Attempt | Score |
|---|---|---|
| v1 | `150518` | 72/100 |
| v2 | `150670` | 69.3333/100 |
| v3 | `150914` | 72.6667/100 |

## v4 validation

| Check | Result |
|---|---|
| Automated tests | 4/4 passed: example, hybrid contract, planlint gate, draft+alias+auto conclusion |
| Synthetic SQLite + correlation + regression + SQL | passed; 34 QA checks |
| UCI Concrete representative regression | passed; 29 QA checks; 1030 → 1005 rows |
| UCI Iris representative group comparison | passed; 24 QA checks; 150 → 147 rows |
| UCI Wine representative group comparison | passed; 24 QA checks; 178 rows retained |
| Draft plan on UCI inputs | all drafts passed planlint |
| Contract aliases | cleaned/statistical/plot/report aliases filled without manual mapping |
| Auto conclusions | report includes computed method, n, p/effect or R² summaries |

Reproduce:

```bash
python3 -B -m unittest discover -s tests -v
```

These are local structural, numerical, and representative-data checks, not official Harbor scores.
