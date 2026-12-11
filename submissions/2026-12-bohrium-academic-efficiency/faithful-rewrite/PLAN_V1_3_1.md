# PLAN v1.3.1

Baseline: v1.3.0, attempt 155005 = 61.0. Attempt 151064 was an unscored sandbox
`ConnectRefused` failure, not a lower-scoring version.

Single variable: writing instructions only. The Skill no longer licenses the model
to correct the author's scientific claim by calibrating its strength. It must
preserve each source proposition and its strength, reorganise or split sentences
for clarity, and put scientific concerns in review fields. `replacement` contains
only publishable paragraph prose. This clause overrides conflicting reference
examples.

No scripts, configuration, pattern lists, gates or extra checks change.

Local validation: five instruction assertions pass; both Python files compile;
only `SKILL.md`, `SUBMISSION.md` and `GITHUB_URL.txt` differ from v1.3.0; package
is 12 text files, 80,263 bytes. No official hidden case or model run was performed.

Rollback: if the score is below 61.0, v1.3.0 remains champion.
