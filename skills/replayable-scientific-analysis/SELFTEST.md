# Self-test record

All checks below were run locally on 2026-12-08 with Python 3.9 and the dependencies in `requirements.txt`.

| Check | Result |
|---|---|
| Synthetic CSV end-to-end | passed; 28 QA checks |
| Synthetic SQLite + correlation + regression + SQL query | passed; 34 QA checks |
| UCI Concrete representative regression | passed; 29 QA checks; 1030 → 1005 rows after recorded exact-duplicate removal |
| UCI Iris representative group comparison | passed; 24 QA checks; 150 → 147 rows after recorded exact-duplicate removal |
| UCI Wine representative group comparison | passed; 24 QA checks; 178 rows retained |
| Failed SQL query + missing required contract field | returned partial/exit 2; preserved cleaned data and earlier analyses |
| PNG inspection | box plot readable; outlier retained and visible |
| Script compilation | passed |

Reproduce the main smoke test:

```bash
python3 -B -m unittest discover -s tests -v
```

These are local structural and representative-data checks, not official Harbor scores or hidden-case results.
