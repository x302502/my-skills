# Seven skill types

There is no official classification in Anthropic's documentation. This table was derived by reverse-reading real skills in the runtime; use it at Step 0 to choose the directory structure and the testing approach before writing.

## Contents

- [Summary table](#summary-table)
- [A — Artifact / Output-format](#a--artifact--output-format)
- [B — Workflow / Procedure](#b--workflow--procedure)
- [C — Router / Dispatcher](#c--router--dispatcher)
- [D — Knowledge / Guardrail](#d--knowledge--guardrail)
- [E — Taste / Style](#e--taste--style)
- [F — Domain-variant](#f--domain-variant)
- [G — Automation / Scheduled](#g--automation--scheduled)
- [Mapping to the plugin set](#mapping-to-the-plugin-set)

## Summary table

| Type | Real examples | Structure | Evals |
|---|---|---|---|
| A Artifact | `docx` `pptx` `xlsx` `pdf` | SKILL.md + `scripts/` when a reusable helper is needed + `assets/` if there are templates | Strongly recommended — objective output |
| B Workflow | `skill-creator` `import-memory` | SKILL.md + `references/` + `agents/` + `scripts/` | Grade by steps completed |
| C Router | `file-reading` | SKILL.md only, usually long | Light — test triggering |
| D Knowledge | `product-self-knowledge` | Short SKILL.md + `references/` | Check correctness |
| E Taste | `frontend-design` | SKILL.md only, short | **Do not force assertions** |
| F Domain-variant | `cloud-deploy` (docs) | SKILL.md + one file per variant in `references/` | Each variant ≥1 case |
| G Automation | `morning` | SKILL.md + `assets/` | Check format |

## A — Artifact / Output-format

Generates or edits a specific file format.

- **Focus**: ready-made scripts so each invocation does not have to rewrite them; library quirks; output paths.
- **Signal that a script is needed**: running tests shows Claude rewriting the same helper (`create_docx.py`, `build_chart.py`) over and over. Write it once, bundle it in.
- **Trap**: stuffing the entire library API documentation into SKILL.md. `pdf` split it out into `REFERENCE.md` and `FORMS.md` — 314 lines of SKILL.md and still not enough room.

## B — Workflow / Procedure

A multi-step, ordered procedure with stopping points to ask the user.

- **Focus**: state the loop at the start and repeat it at the end; be explicit about where flexibility is allowed and what must not be skipped.
- **Trap**: a rigid procedure keeps Claude from adapting when the user jumps in midway. `skill-creator` handles this with one sentence worth copying: *figure out where the user is in the process and jump in at the right spot*.
- **Evals**: grade by steps completed in the right order, rather than matching the final output.

## C — Router / Dispatcher

Does no work itself; reads the situation and points to the right tool or skill.

- **Focus**: a condition → action mapping table that covers every branch. `file-reading` is 372 lines long because it is by nature a lookup table.
- **Trap**: overlap with the target skill. Boundaries must be written right in the description — `file-reading` states "do not use when the file contents are already in context".

## D — Knowledge / Guardrail

Stops Claude from answering from memory when memory may be wrong or stale.

- **Focus**: the description must catch indirect cases too. `product-self-knowledge` states "including coding tasks that use the SDK" — otherwise Claude only looks things up when asked directly.
- **Trap**: stale content. Record the update date and the source right in the reference file.
- **Evals**: check factual correctness, not writing style.

## E — Taste / Style

Aesthetic direction, tone of voice, design standards.

- **Focus**: principles + contrasting examples (this is good, this is bad, and why). `frontend-design` is 71 lines and bundles nothing.
- **Trap**: written as a mechanical checklist, every output comes out identical — the opposite of the skill's purpose.
- **Evals**: subjective output gets a qualitative human review. Forcing assertions grades the wrong thing.

## F — Domain-variant

One workflow, multiple platform or framework variants.

- **Structure**: SKILL.md holds the shared workflow + the logic for *choosing* a variant; each variant gets one file in `references/` (`aws.md`, `gcp.md`, `azure.md`).
- **Focus**: Claude reads exactly one variant file — this is where this type saves the most context.
- **Trap**: variant-specific details leaking up into SKILL.md.

## G — Automation / Scheduled

Runs on a named command or on a schedule, with fixed output.

- **Focus**: the trigger condition must be **narrow**. The description of `morning` says it outright: asking about the calendar does not mean invoking the skill.
- **Usually paired with**: `disable-model-invocation: true` — only the user invokes it.
- **Trap**: a broad trigger makes the skill jump into ordinary questions.

## Mapping to the plugin set

| Planned skill | Type | Structural consequence |
|---|---|---|
| `srs-lookup` | D + F | `references/` holds the document map and glossary; with multiple systems, one file per system |
| `test-case-writer` | A | `scripts/` to generate/validate test case files; `assets/` for the Excel template |
| Commit, review, and report conventions | E or G | Short, SKILL.md only; for G add `disable-model-invocation` |
| Dev ↔ test orchestrator | B | Clear loop, `agents/` holds the prompts for both roles, the "jump in at the right spot" sentence |
