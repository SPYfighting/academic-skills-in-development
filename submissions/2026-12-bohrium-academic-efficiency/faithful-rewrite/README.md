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
- Quota: 4 of 5 used
- Fourth bundle SHA-256: `fb802956d02b9949e388184fd0612fecd1b2de888c926d7ece1ef625c664e132`
- Fourth-version focus: fine-grained AI-pattern taxonomy, pattern codes, second-pass sweep and pattern regression case
- Public material issue: official P01 Word is absent from the public download; recorded in `skills/faithful-rewrite/P01_RUN_RECORD.md`

## Fourth-attempt review

The Playground detail page showed no score and no ARMI identifier. Its expanded error details report verifier return code 125 and a sandbox `ConnectRefused` failure. This attempt provides no content-level score feedback. The remaining quota shown in the platform is 1 of 5, so the next action is to seek organizer handling of this infrastructure failure and rerun the unchanged immutable v1.3.0 package only after the platform confirms the evaluation path is available. The package and reproducible local validation remain at `skills/faithful-rewrite/` and `skills/faithful-rewrite/P01_RUN_RECORD.md`.
