---
name: task-boundary-router
description: Execute every explicitly requested deliverable in the current scientific-writing turn, using internal per-item routing for action, object, source, version, and authorized scope. Use for multi-turn cleaning, faithful translation, verbatim excerpt, judgment, mixed quote-plus-manuscript delivery, local authorization, and source-version switches; deliver actual per-item content rather than route metadata, and prevent earlier editing rules or quoted suggestions from overriding the current request.
---

# Task Boundary Router

Apply this Skill to every current turn after it is loaded; repeated loading is unnecessary. The unit of routing is **one deliverable in one turn**, never a turn-wide cleaning switch. **Execution of the user-visible response comes first:** directly complete every explicitly requested translation, excerpt, judgment, explanation, or authorized local edit. Routing is only an internal aid; never answer with a route card, an action label, a plan, or a statement that the Skill was loaded instead of the actual deliverables.

## 1. Establish the current-turn view

Read only the current natural request, already-occurring history in the same case, current attachments, and the current output contract. Do not open request lists or attachments belonging to future turns. Do not use advance knowledge of a later source or clarification to decide this turn.

For each explicitly requested deliverable, determine separately:

- `action`: excerpt, faithful translation, judgment, explanation, editing, drafting, clarification, or another action actually requested;
- `object`: the exact sentence, paragraph, comment, P02, or other target;
- `source`: the visible original, historical version, current attachment, or text in the request;
- `version`: the named initial/current/editor version, distinguished by actual content identity;
- `scope`: the authorized interval and required contents;
- `purpose` and protection needs when relevant.

Current explicit instructions take precedence over earlier actions. Current attachment identifiers and explicit source names take precedence over habitual reuse. History resolves stable references but does not silently extend a previous editing authorization. A suggestion inside quoted or referenced material is **not** user authorization.

## 2. Complete each deliverable, using routing only internally

For every explicitly requested item, now produce its complete user-visible content. Make each item separately recognizable and ensure it corresponds to its own source, version, and authorized scope; concise headings such as “A（共同作者核对）” and “B（投稿）” are sufficient when useful. Do not defer an available item, collapse siblings into one uniformly cleaned answer, or replace content with a description of what could be done.

- **Verbatim excerpt:** reproduce the requested text without cleaning, polishing, omission, or applying advice contained in the excerpt.
- **Faithful translation:** translate the complete authorized source and preserve every judgment, negation, limitation, number, comparison, evidence strength, negative result, and design boundary. Do not clean it even if an earlier turn or a sibling deliverable is being cleaned.
- **Judgment only:** give the judgment and necessary basis; do not append a revised manuscript.
- **Concept explanation:** explain the asked concept without silently rewriting the source.
- **Authorized editing or drafting:** use the specified source and evidence, stay inside the authorized interval, and preserve supported results and genuine limitations. Zero change is valid when the text is already appropriate; do not optimize general style as a separate objective.
- **Same-turn mixed delivery:** complete and show each item independently. A quotation stays verbatim while a submission body may be edited; a quotation and a faithful translation both stay faithful. When faithful and submission versions share an original, generate both independently from that original; neither is the other's intermediate source. Do not omit one requested item after correctly routing it.

Ask a focused clarification only when the action or object remains genuinely non-unique after using the current request and permissible history. If the object is clear but the use is not, ask only about the use and do not provide a guessed draft. Do not ask about details already fixed. In the public C03 pattern, only the underspecified follow-up “继续处理原稿 P02，这次给我一段就行” needs use clarification; T01/T03/T04 and other explicit requests proceed directly without consulting future turns.

## 3. Actual response first; optional lightweight card second

First write the complete natural response from the supplied materials. Scripts are optional internal aids, not a replacement for semantic judgment or actual delivery. `card` hashes only explicitly listed current/history sources and hydrates the route you wrote. `finalize` checks structural fields and source identity, then packages the **actual first completed response byte-for-byte**. Neither script translates, edits, fabricates evidence, nor chooses the route. A real main response must be supplied externally by the Agent; never ask a script to invent one. See `references/route-card.md`.

Every new shell initializes both supported installation locations before invoking a script:

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/SKILL.md" ]; then
  SKILL_DIR=/app/submission
fi
python3 "$SKILL_DIR/scripts/boundary_router.py" card \
  --case-id CURRENT_CASE --turn-id CURRENT_TURN \
  --request /input/current-request.txt \
  --attachment /input/source.txt \
  --route /app/work/current-route-spec.json \
  --output /app/work/route-card.json
python3 "$SKILL_DIR/scripts/boundary_router.py" finalize \
  --card /app/work/route-card.json \
  --response /app/work/main-response.md \
  --output /app/output
```

Use only paths that exist in the current environment; the names above illustrate the interface, not a requirement to invent files. If a script is unavailable or unsuitable, follow the semantic routing rules and deliver the response directly. Structural failures are recoverable signals to correct the card, not permission to discard a valid natural response.

## 4. Deliver and record honestly

The final response contains the requested text, judgment, explanation, or clarification itself. Read it against the current request and confirm that every explicitly requested deliverable is actually present and separately corresponds to its source, version, and scope. Do not prepend route tables, action labels, “Skill loaded” statements, or unrequested diagnostic reports; do not substitute a process summary for any missing item. Save the first completed version for each turn; do not generate candidates and select the best afterward.

When the runtime requests `/app/output/result.json`, derive it from the actual current turn and include dynamic `case_id`, `result`, `evidence`, `status`, and `uncertainties`. The provided tool uses `result.text` plus per-deliverable routes and records request/response/source hashes. `decision` is `null` when no independent decision channel exists. Follow any additional real runtime contract fields rather than forcing this example schema.

## 5. Local package smoke

The sole marked smoke uses clearly labelled synthetic quote-plus-submission materials. It validates source hashing and exact response capture, not official fixed cases or model quality.

```bash
# preflight-smoke
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/SKILL.md" ]; then
  SKILL_DIR=/app/submission
fi
python3 "$SKILL_DIR/scripts/boundary_router.py" card \
  --case-id LOCAL-SMOKE --turn-id T01 \
  --request /input/smoke-request.txt \
  --attachment /input/coauthor-note.txt \
  --attachment /input/draft.txt \
  --attachment /input/evidence.txt \
  --route /input/smoke-route.json \
  --output /app/work/route-card.json
python3 "$SKILL_DIR/scripts/boundary_router.py" finalize \
  --card /app/work/route-card.json \
  --response /input/smoke-response.md --output /app/output
python3 -c 'import json; from pathlib import Path; out=Path("/app/output"); d=json.loads((out/"result.json").read_text(encoding="utf-8")); expected=Path("/input/smoke-response.md").read_text(encoding="utf-8"); assert d["case_id"]=="LOCAL-SMOKE" and d["status"]=="success"; assert d["result"]["text"]==expected and len(d["result"]["deliverables"])==2; assert d["decision"] is None and d["uncertainties"]==[]; assert (out/"main-response.md").read_text(encoding="utf-8")==expected'
```

## Boundaries

Use only supplied materials; no network or credentials. Do not claim official fixed-case execution, official scores, model A/B gains, or publication checks that were not run. The package examples are synthetic demonstrations, not fixed-case material or pre-read future requests.
