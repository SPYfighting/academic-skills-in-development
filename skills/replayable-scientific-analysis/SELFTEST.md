# Self-test record

All checks below were run locally on 2026-12-08 with Python 3.9 and the dependencies in `requirements.txt`.

## Official baseline

| Version | Attempt | Score |
|---|---|---|
| v1 | `150518` | 72/100 |
| v2 | `150670` | 69.3333/100 |

## v3 validation

| Check | Result |
|---|---|
| Automated tests | 3/3 passed: v1 example, hybrid contract + advisory requirement, planlint failure gate |
| Synthetic SQLite + correlation + regression + SQL | passed; 34 QA checks |
| UCI Concrete representative regression | passed; 29 QA checks; 1030 → 1005 rows |
| UCI Iris representative group comparison | passed; 24 QA checks; 150 → 147 rows |
| UCI Wine representative group comparison | passed; 24 QA checks; 178 rows retained |
| Plan preflight | valid plans pass; missing columns stop before execution with partial result |
| Contract handling | metadata-rich leaf specs and nested result objects both pass |
| Advisory requirements | unresolved evidence is reported as warning, not forced partial |

Reproduce:

```bash
python3 -B -m unittest discover -s tests -v
```

These are local structural, numerical, and representative-data checks, not official Harbor scores.
