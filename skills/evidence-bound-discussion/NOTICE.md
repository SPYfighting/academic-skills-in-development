# Notice

This is an original, self-contained implementation for Bohrium Playground challenge `challenge-b54a152b` (`ARMI:2612.000033v1`). No third-party source code is copied into this Skill.

## Conceptual references

- Local `faithful-rewrite` Skill, in the sibling challenge workspace `2026-12学术效率-科研写作-保真改写与AI特征/outputs/faithful-rewrite`, read on 2026-12-09. The surrounding `academic-skills-in-development` repository declares MIT; the local snapshot was not used to assert a commit. Reused at the architecture level only: discover the real schema, preserve research state, keep claim/source review separate from lexical checks, write an early result, and use a standard-library helper. The discussion-specific source triage, registry and implementation are new.
- [Kiterlin/anti-defensive-writing](https://github.com/Kiterlin/anti-defensive-writing), commit `f516147d017a3fe43ae99192cb89d8261b0c8679`, MIT. Read `SKILL.md` and `LICENSE`. Adapted concepts: distinguish unnecessary disclaimers from necessary methodological limits, use positive scope, avoid stacked hedges, and do not mechanically delete warranted uncertainty. No source text or examples are copied.
- [blader/humanizer](https://github.com/blader/humanizer), release `v4.0.0`, MIT. Read `SKILL.md`, `LICENSE` and the release record. Adapted concepts: direct substantive statements instead of staging, inflation and repetitive qualifiers. Its general human-voice goals are subordinate here to scientific fidelity and the case output contract. No source text is copied.

## Reuse boundary

The Python code, JSON configuration, rules and synthetic cases in this Skill were written for this task. Version 2.0.0 was derived only from this project's own MIT-licensed v1.0.0 package; its scoped code change separates discovered common output-contract documentation from unresolved uncertainties. Version 3.0.0 was derived only from v2.0.0; its scoped code change makes `result.artifacts` enumerate the contract-required files actually present at the final check instead of a hard-coded two-file list. Version 4.0.0 is derived only from v3.0.0; its scoped code change validates the presence of fields explicitly declared in `output_contract.required_result_fields` after standard fields and `result_extra` are assembled. No code or text was copied from public attempts. Public examples from the references are not used as scientific facts or shipped as answers. Optional host models and harnesses retain their own terms. Preserve this package's MIT `LICENSE` when redistributing it.
