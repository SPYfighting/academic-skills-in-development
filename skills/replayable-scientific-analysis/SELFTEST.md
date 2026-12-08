# Self-test record

All checks below were run locally on 2026-12-08 with Python 3.9 and the dependencies in `requirements.txt`.

## v1 baseline

| Check | Result |
|---|---|
| Synthetic CSV end-to-end | passed; 28 QA checks |
| Synthetic SQLite + correlation + regression + SQL query | passed; 34 QA checks |
| Failed SQL query + missing required contract field | returned partial/exit 2; preserved cleaned data and earlier analyses |
| Official Harbor attempt `150518` | 72/100; feedback: solid, refine for completeness and rigor |

## v2 enhancements

| Check | Result |
|---|---|
| Automated test suite | 3/3 passed: example, join+nested contract+regression, classification+confusion matrix |
| UCI Concrete representative regression | passed; 50 QA checks; 1030 → 1005 rows after recorded exact-duplicate removal |
| UCI Iris representative group comparison | passed; 43 QA checks; 150 → 147 rows after recorded exact-duplicate removal |
| UCI Wine representative group comparison | passed; 43 QA checks; 178 rows retained |
| Nested contract + many-to-one join | passed; 29 QA checks; nested leaves and join ledger verified |
| Classification recomputation | passed; held-out metrics and confusion matrix reproduced |
| Skill frontmatter validation | passed |

Reproduce the automated tests:

```bash
python3 -B -m unittest discover -s tests -v
```

These are local structural, numerical, and representative-data checks, not official Harbor scores or hidden-case results.
