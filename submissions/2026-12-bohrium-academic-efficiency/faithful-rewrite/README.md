# Faithful rewrite — ai-e194e609

- Challenge: `ai-e194e609`
- ARMI: `ARMI:2612.000030v1`
- Route: Harbor external verifier via `playground submit`
- Skill: `skills/faithful-rewrite/`
- Current skill version: 1.3.0
- Skill commit: `8c60103`
- Immutable tag: `faithful-rewrite-v1.3.0`
- First attempt: `150516`, score 53/100, partial
- Second attempt: `150662`, score 58.33/100, partial
- Third attempt: `150916`, score 58.33/100, partial
- Fourth attempt: `151064`, Harbor verifier infrastructure failure on 2026-12-09; no score or ARMI identifier
- Fifth attempt: `151822`, job `122073`, latest CLI state received / evaluating; score pending
- Quota snapshot: API reports `used=4/5` and `countsTowardQuota=false`; conservatively treat the page limit as exhausted
- Fourth bundle SHA-256: `fb802956d02b9949e388184fd0612fecd1b2de888c926d7ece1ef625c664e132`
- Fourth-version focus: fine-grained AI-pattern taxonomy, pattern codes, second-pass sweep and pattern regression case
- Public material issue: official P01 Word is absent from the public download; recorded in `skills/faithful-rewrite/P01_RUN_RECORD.md`

## Fourth-attempt review

The Playground detail page showed no score and no ARMI identifier. Its expanded error details report verifier return code 125 and a sandbox `ConnectRefused` failure. This attempt provides no content-level score feedback. On 2026-12-09, the unchanged immutable v1.3.0 bundle and its original real trace were submitted as attempt `151822` to isolate the evaluation path. The first CLI response reported `queued / awaiting_receipt`. The latest status query reports `received / evaluating`, with no score yet and `workerReceivedAt` still null. The bundle digest remained `fb802956d02b9949e388184fd0612fecd1b2de888c926d7ece1ef625c664e132`. No Skill change or content-score claim is attached to this retry. The API quota snapshot says `used=4/5` and `countsTowardQuota=false`; follow the contest page conservatively and create no further attempts.
