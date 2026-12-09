# Synthetic contract example

This example demonstrates explicit unit, SEM, ANOVA, panel-label, and JSON-Schema output-contract compilation. It is synthetic and is not a formal test case.

```bash
python scripts/run.py contract --input examples/contract_case --work /tmp/rdv-contract-work
python scripts/run.py all --input examples/contract_case --work /tmp/rdv-contract-work --output /tmp/rdv-contract-output
```
