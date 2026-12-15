# Eval standard

Read this file when writing evals for a skill, deciding whether a skill is done, or reviewing someone else's evals. It says what a good eval set and a good run look like. The mechanics of running them (parallel runs, grading, benchmark aggregation, the review viewer, the description optimizer) belong to Anthropic's `skill-creator`; this file points at its tools instead of repeating them, so the two cannot drift apart.

## Contents

- [E1 — Evals first, documentation second](#e1--evals-first-documentation-second)
- [E2 — Test case format](#e2--test-case-format)
- [E3 — The baseline](#e3--the-baseline)
- [E4 — Assertions](#e4--assertions)
- [E5 — Test prompts must be heavy enough](#e5--test-prompts-must-be-heavy-enough)
- [E6 — Runs, measurement and workspace](#e6--runs-measurement-and-workspace)
- [E7 — Trigger evaluation](#e7--trigger-evaluation)
- [E8 — Read transcripts, generalise, do not patch](#e8--read-transcripts-generalise-do-not-patch)
- [E9 — Models and the Claude A / Claude B loop](#e9--models-and-the-claude-a--claude-b-loop)
- [Done criteria](#done-criteria)

## E1 — Evals first, documentation second

Run Claude **without the skill** on a real task → record the concrete failures → turn them into 3 or more test cases → measure the baseline → write just enough skill to pass → repeat.

The reverse order produces a skill that solves an imaginary problem.

## E2 — Test case format

One folder per case under `evals/`, the layout `skill-creator` and `claude plugin eval` both read. The case name is the folder name: lowercase, digits, hyphens, starting with a letter, saying what the case tests.

```
evals/
└── flags-broken-reference-link/
    ├── prompt.md            settings block, then the prompt exactly as a user types it
    ├── case.yaml            schema_version (quoted), name, expected_outcome
    ├── graders/             one statement per file: 01-reports-broken-link.md, 02-…
    ├── files/               input files, only when the case needs them
    └── place-files.sh       copies files/ into the run directory; named in case.yaml
```

The rules that break a case most often:

- `schema_version: "1.1"` in quotes — a bare `1.1` is read as a number and the case fails to load.
- Every grader starts with the fixed block `type: llm` / `focus: trace` / `weight: 1`; a file without it is ignored. A case with no grader fails to load, so keep `01-expected-output.md` as a placeholder until real assertions exist.
- Free text never goes in the `prompt.md` settings block; it ends at the first `---`.

Full syntax: the "Test cases" section of `skill-creator/references/schemas.md`. Copy-ready frames: `assets/eval-case/`.

`evals/evals.json` is the older format. Read it, do not write new tests in it; a case folder with the same case name supersedes an entry.

`evals/` stays in the repo but does not ship: `skill-creator`'s `package_skill.py` leaves a root `evals/` out of the `.skill` file, so fixtures inside it (even a nested `SKILL.md`) never reach claude.ai.

## E3 — The baseline

| Situation | Baseline |
|---|---|
| New skill | The same prompt with no skill at all (`without_skill`) |
| Changing an existing skill | A snapshot of the skill taken before the first edit (`old_skill`) |

A baseline run must not reach the skill by another route: tell it not to load skills or read skill directories, and check its transcript for it.

## E4 — Assertions

- **Objective and about the result.** "Reports `references/missing.md` as a broken link" — not "the answer is good", and not about where a harness saved a file.
- **Outcome vs process.** An assertion that names the skill's own files or tools ("runs `scripts/check_skill.py`", "reads `references/validation.md`") is a *process* assertion: the baseline cannot pass it by construction. Name its grader file `NN-process-<words>.md` and report it apart from the with/without delta, which is computed on outcome assertions only.
- **Discriminating.** An assertion both configurations pass in every run measures nothing; replace it with one that captures what the skill adds, or drop it.
- **Subjective skills** (style, tone, design) get a qualitative human review instead of forced assertions.

## E5 — Test prompts must be heavy enough

Claude consults a skill only for tasks it cannot finish neatly on its own. A one-step prompt ("read this PDF") may not trigger even with a perfect description. Prompts must look like real users: file paths, column names, module names, internal abbreviations, typos, a little backstory, mixed languages where the team mixes them.

## E6 — Runs, measurement and workspace

- **Runs per configuration**: 1 is a smoke test; 3 or more give a variance worth quoting. State which one a report used.
- **Record per run**: pass rate, total tokens, duration. Tokens and duration come from the run's completion notice and are lost if not written down at once (`timing.json`).
- **Aggregate** with `skill-creator`: `python -m scripts.aggregate_benchmark <workspace>/iteration-N --skill-name <name>`, then `eval-viewer/generate_review.py` for a human to review the outputs.
- **Workspace** outside the skill directory: `.outputs/<skill>-workspace/iteration-N/<case>/{with_skill,without_skill}/`, git-ignored. Run outputs, transcripts, grading and benchmark files never go inside the skill.
- **Machine load**: model runs and `claude -p` are heavy jobs. Check `memory_pressure` and swap first, run at most 2 at a time unless the user says otherwise, and tell the user how many runs start and how to stop them.

## E7 — Trigger evaluation

- **Set**: about 20 queries in `evals/trigger-eval-set.json` as `[{"query": "...", "should_trigger": true}]` — the schema `skill-creator/scripts/run_eval.py` reads directly. 8–10 of each.
- **Should-not** queries are **near-misses**: same keywords, different need ("fix the frontmatter of a Hugo post" for a skill-authoring skill). Obviously unrelated prompts test nothing.
- **Measure**: `run_eval.py` with 3 runs per query and a 0.5 trigger threshold. To change the description, `run_loop.py` splits 60/40 and picks the description by its **held-out** score, never the training score.
- **Gotcha**: `run_eval.py` writes a temporary command file under the nearest `.claude/commands/` above the working directory. Start it from the workspace, never from inside a repository that must stay unmodified.
- **Bar**: held-out accuracy ≥ 80% before calling triggering verified.

## E8 — Read transcripts, generalise, do not patch

Read the **whole transcript**, not just the final output. A skill that makes Claude wander — opening files it does not need, rewriting an existing helper — is a sign to cut, even when the output is right. When several runs write the same helper script, bundle that script.

Fitting the skill to 3 test cases is overfitting. When feedback points at one mistake, ask *why* Claude made it and fix the principle, not "in case X do Y". Keep each round in its own `iteration-N/` directory so the viewer can show the previous output beside the new one.

## E9 — Models and the Claude A / Claude B loop

Work with one instance (**A**) to write the skill, test with another instance (**B**) that has the skill loaded, on a real task. Bring B's concrete drift back to A: "B forgot to filter test accounts although the skill mentions it — is that point not prominent enough?"

Test on every model the skill will run on (Haiku, Sonnet, Opus). What is enough for Opus can be too little for Haiku.

## Done criteria

A skill is done for a release when all of these hold:

1. `check_skill.py --strict` is clean on the profile it ships with.
2. At least 3 functional cases, each with at least one outcome assertion that the baseline fails.
3. With-skill outcome pass rate beats the baseline by at least 10 percentage points, at a token and time cost the team accepts.
4. Trigger evaluation run, held-out accuracy ≥ 80%.
5. Transcripts read; no open finding at High severity (definitions in `references/verification.md`).
