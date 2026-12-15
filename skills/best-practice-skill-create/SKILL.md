---
name: best-practice-skill-create
description: >
  Internal standard for creating, reviewing, verifying and revising Agent Skills in the
  plugin set: directory layout and frontmatter rules, writing style, validation thresholds,
  eval standards and a read-only verification protocol. Use when someone creates or edits a
  skill, reviews or audits a skill written by someone else, verifies a skill without
  changing it, asks why check_skill.py flags a skill, asks whether a repeated process should
  become a skill, or asks whether long task-specific knowledge belongs in CLAUDE.md or in a
  skill reference.
  Triggers: "create a skill", "review this skill", "verify this skill", "VERIFY_ONLY", "skill frontmatter".
  Not for blog posts or config files that merely have frontmatter or YAML, not for using an
  existing skill to do a task, and not for human skills such as public speaking.
metadata:
  status: stable
  version: 0.6.3
  scope: internal
---

# Skill authoring standard

Defines directory layout, frontmatter and writing style for every skill in the plugin set. Apply when creating, editing and reviewing.

Numeric thresholds, hard errors and the scoring process live in `references/validation.md`. Full frontmatter detail and substitution variables live in `references/frontmatter-full.md`. Body and script rules that are only summarised here live in `references/body-and-script-rules.md`.

## Step 0 — Decide whether a skill is needed

When someone asks to build a skill, answer this step first: say which option below fits and why, before any layout.

| Need | Use |
|---|---|
| Simple task, can be done directly | The current agent |
| Needs isolated context or runs independently | Subagent |
| Repeated process where Claude picks the steps | **Skill** |
| Several agents in a fixed topology, re-runnable | Workflow (`workflows/*.js`, plugin level) |
| Short rules applied across the whole project | CLAUDE.md / AGENTS.md |
| Specialised knowledge needed only for some tasks | Skill + references |

Decide by scope and by when it must be loaded; both knowledge and procedures can belong in a skill.
Long knowledge used only in some tasks (a glossary, an API catalogue) goes in a skill reference with a read condition and a lookup pattern such as `grep -n "<term>"`, so Claude never reads it whole; CLAUDE.md keeps only the few terms every task needs.

Once it is clearly a skill, pick the **type** before choosing a structure — artifact, workflow, router, knowledge, taste, domain-variant or automation. Each type has its own structure and test approach; see `references/skill-types.md`.

Then check: does Claude already know this? Prefer internal APIs, house conventions and concrete workflows. Common knowledge can still help consistent execution; measure it with an eval with and without the skill instead of dropping it just because it is not new.

## Directory layout

★ = required file or spec-recommended directory · ○ = optional resource

Rule provenance: F2/F4 and the portable field set follow the spec; features prefixed with Claude belong to the Claude Code runtime. Directory placement, writing style and review thresholds are internal conventions and heuristics. When advising on a file, field or directory, say which of these a rule is — spec requirement, Claude Code runtime, or team convention / checker rule — and do not present a convention as a spec requirement.

```
<skill-name>/
├── SKILL.md                       ★ REQUIRED
├── references/                    ★ Claude READS → costs context
├── REFERENCE.md                   ○ variant when there are only 1–2 files
├── scripts/                       ★ Claude RUNS → source usually not loaded
│   └── requirements.txt           ○
├── <package>/                     ○ when code is large: __init__.py + modules
├── assets/                        ★ Claude COPIES into output
├── templates/ | themes/ | fonts/  ○ assets renamed after their content
├── examples/                      ○ complete samples to copy and adapt
├── agents/                        ○ subagent prompts internal to the skill
├── tests/                         ○ regression tests for the bundled scripts
└── evals/                         ○ test cases for the skill itself; stays in the repo, not packaged
```

### S1 — Default to no subdirectories

Most skills need only `SKILL.md`. Create a directory when there is a real need. Delete every empty directory before committing.

### S2 — Classify by load mechanism, not by file type

| Question | Destination |
|---|---|
| Does Claude need to **read and understand** it? | `references/` |
| Does Claude only need to **run** it? | `scripts/` |
| Does the file go straight into **output**, unread by Claude? | `assets/` |
| Is it a complete sample to **refer to**? | `examples/` |

### S3 — Few files may stay flat

One or two reference files: either layout works — `references/` (what the scaffold creates) or flat files right next to `SKILL.md`. Flat reference documents use upper-case names (`REFERENCE.md`, `FORMS.md`), as Anthropic's `pdf` skill does. Three or more: group them under `references/`.

### S4 — Prefer the three conventional directory names

The spec recommends `references/`, `scripts/`, `assets/` and allows other files and directories. Prefer these three by team convention; `examples/`, `evals/`, `agents/`, `tests/` are also valid. A warning from one linter does not prove a platform limit.

### S5 — Keep only files that serve distribution or use

Prefer putting README/CHANGELOG at repo level when they serve only human readers. Keep `LICENSE`/`LICENSE.txt` in the package when the licence must ship with it; the spec lets `license` point to that file. A file's existence does not load its contents into context.

### S6 — Every resource needs a clear point of use

Files in `scripts/` `references/` `assets/` are loaded only when the agent meets a reference to them. Documents need an explicit access path; modules that are imported, or assets consumed by a script, need no separate listing in SKILL.md.

References are transitive: SKILL.md → `references/<guide>.md` → `scripts/extract.py` still reaches the script. But **always write the full extension** — `scripts/check.py`, not `scripts/check`.

### S7 — File names follow the language of their extension

Default is kebab-case (`a-b-c`): lowercase, digits, single hyphens, no spaces. Where a language's own tooling expects another style, follow the language — a Python file with a hyphen cannot be imported, a Java class must match its file name.

| Extension | Style | Example |
|---|---|---|
| `.py` `.rb` `.rs` `.go` | snake_case | `check_skill.py`, `test_tools.py` |
| `.java` `.kt` `.cs` `.swift` | PascalCase (matches the class) | `ReportBuilder.java` |
| `.ps1` | Verb-Noun PascalCase | `Get-Report.ps1` |
| everything else (`.md` `.sh` `.js` `.ts` `.json` `.yaml` `.txt` …) | kebab-case | `routes-selectors.md`, `run-tests.sh` |

Only the part before the first `.` is checked, so `report.schema.json` and `api.test.ts` are fine. Exempt: `SKILL.md` and its templates, `LICENSE*`, human files (README, CHANGELOG, AGENTS), flat upper-case reference documents at the skill root (S3), names a tool fixes (`Makefile`, `Dockerfile`, `Cargo.toml`, `go.mod`, `__init__.py`), a leading `_` on a private Python module, and everything under `assets/`, whose names the output format or the upstream source sets. `check_skill.py` warns on violations; exempt other fixed names, such as a vendored schema tree or numbered migrations, with `--ignore-names=<glob>`.

## Frontmatter

### F1 — Pick a profile before writing

| Distribution target | Allowed fields |
|---|---|
| Claude Code only (including plugins) | All |
| claude.ai / Skills API / `package_skill.py` | Exactly 6: `name` `description` `license` `compatibility` `metadata` `allowed-tools` |

Fields outside the spec make the upload **fail hard**. Any skill that may be used through Cowork/claude.ai should be limited to the 6 fields from the start.

### F2 — Custom fields go under `metadata`

```yaml
# WRONG
category: business
keywords: [idea, validation]

# RIGHT
metadata:
  category: business
  keywords: "idea, validation"
```

### F3 — Do not declare fields at their default value

`user-invocable: true` and `disable-model-invocation: false` are the defaults.

### F4 — Naming rules

- Lowercase letters, digits, hyphens. Max 64 characters; no leading or trailing `-`, no `--`.
- **Must match the directory name.**
- No `anthropic` or `claude` in the name: the Skills API and claude.ai reject them. The checker makes this an error on the portable profile and a warning on claude-code.
- Prefer gerund form: `processing-pdfs`, `analyzing-spreadsheets`. Noun phrases are acceptable: `pdf-processing`.
- Avoid vague names: `helper`, `utils`, `tools`, `data`.

### F5 — Description: prose first, triggers after

Max 1,024 characters, third person, says both *what* and *when*.

There are two opposing pressures. Claude tends to **undertrigger** — not using a skill when it should — so concrete trigger phrases are needed. Overstuff it and it counts as keyword stuffing (thresholds in `references/validation.md`).

The way out: **one real prose sentence, then the trigger list**.

Take the trigger phrases from the people who will use the skill: before writing them, ask how they actually word the request — their verbs, abbreviations, language. Phrases invented by the author match the author's vocabulary, not the team's, and the skill undertriggers on real prompts.

The full formula, taken from the real `docx` and `file-reading` skills:

`<what it does> + <concrete triggers: file extensions, phrases, situations> + <anti-trigger: when NOT to use>`

The anti-trigger cuts near-misses — prompts that share keywords but actually need something else. `docx` says "Do NOT use for PDFs, spreadsheets, Google Docs"; `file-reading` says "not when the file content is already in context". Without it, the skill jumps into ordinary questions too.

**All "when to use" information lives in the description**, not the body. The body is loaded only after triggering — trigger guidance placed there arrives too late.

```yaml
description: >
  Judges whether an idea is worth trying, based on evidence and real resources.
  Use when the user describes an idea and wants a frank assessment, or needs to
  compare several directions before investing.
  Triggers: "validate this idea", "should I build this", "compare these ideas".
  Not for general market research or investment advice that is not about a specific idea.
```

`description` + `when_to_use` share a 1,536-character cap in the listing. Put the main use case first.

### F6 — `context: fork` only for skills with a concrete task

Fork a "here are the project conventions" skill and the subagent receives guidance with nothing to do, and returns empty.

## Body

### B2 — Keep the body thin

Under 500 lines and under 5,000 tokens. Content is loaded into the conversation on invocation; whether it survives compaction depends on the runtime. State scope and timing explicitly, so guidance for one task does not become a constraint on every later task.

### B7 — List supporting resources when they exist

Place references at the step that uses them, or gather them in this section. A single-file skill needs no empty section.

```markdown
## Related files
- `references/<topic>.md` — <content> · look up with `grep -n "<pattern>"`
- `scripts/<action>.py` — <function> · **run**: `python scripts/<action>.py <args>`
```

Say **run** or **read** explicitly: "Run `analyze.py` to extract fields" is very different from "See `analyze.py` to understand the algorithm".

Every reference carries a **read condition**, not just a name. "`references/<topic>.md` — when code and docs conflict" tells Claude when to open it; "`references/<topic>.md` — conflict handling rules" does not. Separate the *always read* group from *read when needed* if both exist.

### B12 — Point at scripts with `${CLAUDE_SKILL_DIR}`

This variable is substituted in **both the body and Bash rules in `allowed-tools`**, so bundled scripts run without a permission prompt:

```yaml
---
name: extract-docs
allowed-tools: Bash(${CLAUDE_SKILL_DIR}/scripts/extract.py *)
---
Run `${CLAUDE_SKILL_DIR}/scripts/extract.py <file>`.
```

### B13 — Inject dynamic context with `!` + a backticked command

Write `!` immediately followed by a command in single backticks, at line start or after whitespace (example: `examples/minimal-skill.md`). Never write that literal pattern in SKILL.md as documentation — it gets executed. Runs before Claude sees the content. A failing command **cancels the whole skill invocation** — append `|| true` to commands expected to exit non-zero.

### Other body and script rules

Full text with examples in `references/body-and-script-rules.md`. Open it when a rule below needs justification or an example.

| Rule | Summary |
|---|---|
| B1 | Third person in the description, imperative mood in the body |
| B3 | Write only what Claude does not know; every paragraph must earn its tokens |
| B4 | One piece of information lives in one place, SKILL.md or references |
| B5 | References one level deep; every file linked directly from SKILL.md |
| B6 | Reference files over 100 lines get a table of contents |
| B8 | Match freedom to fragility: prose → pseudocode → fixed script |
| B9 | One default, not a menu of options |
| B10 | Consistent terms; no time-stamped information outside an "Old patterns" block |
| B11 | Long procedures ship a checklist and a validate → fix → repeat loop |
| B14 | Reasons over dense ALWAYS/NEVER; hard only on contracts |
| C1 | Scripts handle their own errors, with explicit fallbacks |
| C2 | No magic constants; comment the reason for every number |
| C3 | Forward slashes in every path |
| C4 | Declare dependencies; the Claude API has no network at runtime |
| C5 | MCP tools use the full `Server:tool` name |

## Eval & Verify

Three modes; pick by what the user asks for.

- **BUILD** — creating or changing a skill. For a new skill, the first answer covers, in order:
  1. Step 0: is a skill the right tool, or would CLAUDE.md, a subagent or doing the task directly do?
  2. Real phrasings: ask how users will actually word the request (F5).
  3. Baseline: try the task without any skill first and note where the result falls short.
  4. Tell the user that the description alone decides when the skill is used, so it must carry three parts, and name all three: what the skill does, which phrases or situations trigger it, and when not to use it (F5).
  5. Layout: start with `SKILL.md` only (S1); add `references/`, `scripts/` or `assets/` when a concrete file needs one.

  Then write evals before the body: turn the recorded failures into test cases, write just enough skill to pass, repeat. Read `references/evaluation.md` before writing the first test case; it holds the case format, baseline rules, assertion rules, trigger evaluation and the done criteria.
- **REVIEW** — someone asks to review, check or sanity-check a skill. Run `check_skill.py` on it, then read the whole "Review checklist" section of `references/validation.md` (a grep hit is not enough) and say which items fail; report what blocks the skill before minor problems. Change files only when asked.
- **VERIFY_ONLY** — audit an existing skill and report, changing nothing. Read `references/verification.md` before the first command: the no-edit contract starts at step 1, and the file holds the checklist, severity levels, verdict rules and report template.

This standard says what must be true. Running evals, benchmarks, the review viewer and description optimisation is `skill-creator`'s job; use its scripts rather than writing new ones.

## Scaffold

Run `python3 ${CLAUDE_SKILL_DIR}/scripts/scaffold_skill.py <skill-name>`. It creates only `SKILL.md`, per S1. Add `--with=references,scripts,assets,examples` **when the need is already known**, not before.

## Related files

### Scripts — run, do not read

Requires Python 3.10+. The scaffold needs only the standard library; the checker needs PyYAML.
Install dependencies with `python3 -m pip install -r "${CLAUDE_SKILL_DIR}/scripts/requirements.txt"`.
Run the regression tests when editing the scripts, from the root of the source repo (they are not installed with the skill): `python3 -m unittest discover -s dev/best-practice-skill-create/tests -v`.

- `scripts/scaffold_skill.py` — scaffolds a new skill.
  **Run**: `python3 ${CLAUDE_SKILL_DIR}/scripts/scaffold_skill.py <name> [--with=references,scripts]`
- `scripts/check_skill.py` — checks a skill against this standard.
  **Run**: `python3 ${CLAUDE_SKILL_DIR}/scripts/check_skill.py <path> [--strict] [--profile=portable|claude-code] [--allow-dirs=dir-name] [--ignore-names=glob]`
  Checks: frontmatter, keyword stuffing, unfilled placeholders, unexpected directories, human-only files,
  file names (S7), code fences, internal Markdown links (inline and reference-style, letter case included),
  unreferenced documents, estimated token thresholds, tables of contents, reference depth. Inline paths are only followed for files that exist;
  to detect a missing target, use a Markdown link. Does not analyse Python imports. Exit 0 clean / 1 error / 2 warning / 3 usage error.

After editing a skill, run `check_skill.py` and keep fixing until it is clean — this is the mandatory
feedback loop from B11. Clean is necessary, not sufficient: the checker cannot judge content, so the evals decide when the skill is done.

### Reference — read when needed

- `references/evaluation.md` — eval standard (E1–E9): case folders, baseline, outcome vs process
  assertions, runs and workspace, trigger evaluation, done criteria. Read before writing or judging evals
- `references/verification.md` — VERIFY_ONLY protocol: no-edit contract, checklist, evidence tags,
  severity, verdict rules, score rubric, report template. Read before verifying a skill
- `references/validation.md` — token thresholds, hard errors, the reachability mechanism,
  keyword stuffing rules, 6 LLM scoring dimensions, full review checklist, CI integration.
  Read when reviewing a skill, when a checker message needs explaining, or when setting up CI
- `references/skill-types.md` — seven skill types derived from real skills, each with structure,
  focus, test approach, common traps. Read at Step 0 when choosing a structure
- `references/structure-catalog.md` — four-tier directory catalog, survey of real repos,
  actual line counts of Anthropic skills, three complexity levels, the `agents/` boundary.
  Read when the layout above does not settle where a file goes
- `references/frontmatter-full.md` — full field table, substitution variables, arguments,
  `skillOverrides`, spec vs Claude Code boundary, wrong/right examples.
  Read when using a field beyond `name` and `description`, or a substitution variable
- `references/body-and-script-rules.md` — full text and examples for rules B1, B3–B6, B8–B11, B14, C1–C5.
  Read when writing or reviewing a body or script and the summary table is not enough

### Output templates — copy, do not read

- `assets/SKILL.md.template` — empty SKILL.md frame
- `assets/eval-case/` — one test case folder (`prompt.md`, `case.yaml`, placeholder grader); copy it to `evals/<case-name>/`

### Examples

- `examples/minimal-skill.md` — single-file skill with dynamic injection and `allowed-tools`
- `examples/complete-skill.md` — skill with references/scripts/assets/evals, and how to organise
  the "Related files" section to separate always-read from read-when-needed

### Test cases for this skill

They live in the source repo under `dev/best-practice-skill-create/evals/` and are not installed with the skill.

- `<case-name>/` — six functional cases (E2 format); run them when editing this standard to check nothing breaks
- `trigger-eval-set.json` — 20 should/should-not trigger queries for `run_eval.py` (E7)

Sources: [Agent Skills specification](https://agentskills.io/specification) and [Claude Code skills](https://code.claude.com/docs/en/skills).
The thresholds and team conventions are not general requirements of the spec.
