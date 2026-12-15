# Verification protocol (VERIFY_ONLY)

Read this file before the first command when asked to verify, audit or check a skill **without changing it**. It defines the no-edit contract, the steps, how findings are graded and how the verdict is decided, so two reviewers reach the same verdict on the same evidence. Eval mechanics follow `references/evaluation.md`.

## Contents

- [The no-edit contract](#the-no-edit-contract)
- [Scope](#scope)
- [Evidence tags](#evidence-tags)
- [Checklist](#checklist)
- [Severity](#severity)
- [Verdict rules](#verdict-rules)
- [Quality score](#quality-score)
- [Report template](#report-template)
- [Traps seen in practice](#traps-seen-in-practice)

## The no-edit contract

The contract starts at step 1, before anything else runs:

1. Record a hash of every file in the skill and `git status` of its repo.
2. Copy the skill to the workspace (`.outputs/<skill>-verify/skill-snapshot/<skill-name>/` — the directory name must stay the skill's name or the name check fails) and run everything against the copy. Run Python with `PYTHONDONTWRITEBYTECODE=1` so no `__pycache__` appears.
3. Give each model run its own copy of any input files, so a run that edits its input is caught by `diff -r` and cannot affect another run.
4. At the end, hash again and compare. Any difference, outside files the user asked for, makes the verdict **FAIL** whatever else was found.

Never change SKILL.md, apply a fix, or optimise the description in this mode. Recommendations go in the report.

## Scope

| Scope | Includes | Use when |
|---|---|---|
| `static` | Steps 1–5 | Quick review; no model runs |
| `full` | Steps 1–8 | Default for a release decision |

Model runs cost money and machine time. Before step 6 or 7, state the number of runs and the expected duration, and follow the machine-load rule in `references/evaluation.md` (E6). Whatever is skipped is reported as `[U]`, never implied.

## Evidence tags

Every finding carries one tag and a pointer to its evidence (`file:line`, a command with its exit code, a probe, a run directory). This holds wherever the finding appears: tables, the executive summary and running prose alike. A finding mentioned in prose without a tag counts as untagged, and so does a tag without a pointer. Each row needs its own pointer: "same as above" is not one. Before writing the report, check every tag against the commands this session actually ran: a check that ran is [V] with its result, never [U] "not found".

- **[V] verified** — reproduced by a command, probe or run in this session.
- **[A] assumption** — from documentation or prior knowledge, not reproduced here. Say what would verify it.
- **[U] untested** — not checked. Say why.

A finding with no evidence does not go in the report.

## Checklist

Copy this into the reply and tick it off:

```
- [ ] 1. Contract: hashes + git status recorded, snapshot made
- [ ] 2. Static: skill-creator quick_validate; check_skill.py --strict on both profiles; the skill's own tests
- [ ] 3. Content: review checklist in references/validation.md; self-consistency (does the skill follow its own rules?)
- [ ] 4. Tooling probes: minimal skills in the workspace that should pass and should fail each check the skill's scripts claim
- [ ] 5. Architecture: progressive disclosure, read conditions, duplication (B4), stale numbers (B10), token budget
- [ ] 6. Functional: existing cases + at least one new case, with and without the skill (E3)
- [ ] 7. Trigger: trigger-eval-set.json through run_eval.py (E7)
- [ ] 8. Benchmark: aggregate, viewer, analyst notes (non-discriminating and process assertions, cost)
- [ ] 9. Contract: hashes compared, git status unchanged
```

Probes (step 4) matter most when the skill ships a checker: a checker that passes the skill's own documented "wrong" examples is a High finding even if the skill itself is clean.

## Severity

| Level | Meaning | Example |
|---|---|---|
| **High** | Someone following the skill gets a wrong result or wrong guidance, or the skill's tooling contradicts its own rules | The checker passes the documented wrong example; a rule recommends a layout the checker rejects |
| **Medium** | Triggering, consistency or maintainability suffers; the skill breaks one of its own rules | No anti-trigger although the skill requires one; stale numbers |
| **Low** | Cosmetic or local; no wrong result | A heading variant not recognised; a duplicated template |

When unsure between two levels, take the higher and say why.

## Verdict rules

Apply in order; the first rule that matches decides:

1. **FAIL** — any of: a spec hard error (quick_validate or `check_skill.py` error on the shipping profile); the skill was modified during verification; with-skill outcome pass rate ≤ baseline.
2. **NEEDS IMPROVEMENT** — any of: at least one High finding; trigger evaluation not run, or held-out accuracy < 80%; outcome delta < +10 points; functional evaluation not run (`static` scope can never reach PASS).
3. **PASS** — none of the above.

State which rule decided the verdict.

## Quality score

The score summarises; the verdict rules decide. Score each area 0–10 against the anchors, then weight.

An area that was not run (`[U]`) is not scored — a guess would hide the gap. Leave it out, scale the total to 100 by the weights that were scored (`points × 100 / scored weight`), and print both numbers, for example `66/85 → 78/100`.

| Area | Weight | 10 means | 5 means |
|---|---|---|---|
| Spec compliance | 15 | Validators clean, both profiles | Warnings only |
| Instruction quality | 20 | Clear, consistent, follows its own rules | Several self-violations |
| Architecture and resources | 15 | Every file reachable with a read condition, no duplication | Orphans or duplication |
| Tooling correctness | 15 | Every probe behaves as documented | One documented case misbehaves |
| Triggering | 10 | Held-out ≥ 90% | Held-out 60–80% |
| Functional | 15 | Outcome delta ≥ +30 points | Delta +10 points |
| Context efficiency | 10 | Body ≤ 60% of the budget, cost justified | Body near the budget |

## Report template

```markdown
# Verification report: <skill> <version>
Date · model · commit · workspace · contract result (hashes equal / git status clean)

1. Executive Summary — verdict, score, the 3 findings that matter most
2. Specification Compliance — table: check, result, evidence
3. Instruction Quality — strengths, self-violations
4. Architecture and Resource Review — disclosure, scripts, probe results
5. Trigger Evaluation — accuracy by split, or [U] with the reason
6. Functional Evaluation — table per case: with / without, notes
7. Performance Benchmark — pass rate (outcome, process), tokens, time, runs per config
8. Issues by Severity — table: id, level, issue, evidence
9. Recommended Improvements — ordered, none applied
10. Final Quality Score — table from the rubric
11. Verification Verdict — PASS / NEEDS IMPROVEMENT / FAIL and the rule that decided it
```

## Traps seen in practice

- A snapshot copied to a directory with another name fails the name check — a false error caused by the harness.
- Assertions that name the skill's files inflate the delta; report them as process assertions (E4).
- One run per configuration: the stddev is across cases, not runs. Say so.
- A baseline subagent may read the skill anyway if it lives in the same repo; check its action log.
- `run_eval.py` writes under the nearest `.claude/commands/`; run it from the workspace (E7).
- The skill under review may teach a rule its own checker rejects. Run the skill's advice through its checker.
