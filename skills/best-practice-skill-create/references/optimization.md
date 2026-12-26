# Optimisation rules for a new skill

Read this file twice while building a new skill: O1–O4 before writing the body, O5–O6 after the first version passes its evals. Apply O7 whenever a mistake repeats. Goal: the shortest skill that still changes what Claude does, with proof that the work is right.

## Contents

- [Before writing the body](#before-writing-the-body): O1 split the work · O2 completion conditions · O3 runnable checks · O4 prove each script
- [After the first version passes](#after-the-first-version-passes): O5 cut · O6 keep the cut only if it holds
- [When a mistake repeats](#when-a-mistake-repeats): O7 fix it at the highest level
- [Do not over-apply](#do-not-over-apply)
- [Evidence](#evidence)

## Before writing the body

### O1 — Split the work: script, prose or nothing

| Content | Goes to |
|---|---|
| Same input always gives the same result (parse, count, convert, validate, collect evidence) | `scripts/` |
| Needs context, trade-offs or taste | Ordered steps in SKILL.md |
| Needed only in some cases | `references/`, with a read condition |
| Claude already does it, or `--help` or a config file already says it | Nowhere |

**If code or exact maths can decide it, let code decide it.** Totals, counts, formats, schemas, duplicates, links and thresholds go to a script that exits non-zero on failure, not to a sentence asking Claude to be careful. A script gives the same answer every run; a sentence can be skipped or misapplied. SKILL.md then says only when to run it and what to do when it fails.

The script must measure the real requirement. "The output file exists" does not prove that its content is right. When only part of a requirement is computable, script that part and leave the rest to a judgement step that says what it could not verify.

A skill with nothing to compute needs no script. Add one when a mechanical step exists, not to look thorough.

### O2 — End every step on a condition Claude can check

"Review the chapter" invites stopping early. "Every command in the chapter has a source link" can be checked and covers everything. For the last step, name the evidence that proves the result: the real output, file or screen, not "it should work".

### O3 — Prescribe only checks that run in the target environment

Run each prescribed command once where the skill will be used. If a tool may be missing, give the fallback or drop the check: a check that cannot run spends steps and proves nothing. Make a failing check name the place and the fix, so Claude can act on it.

### O4 — Prove each script on a unit done by hand

Do one unit by hand, run the script on the same unit, and compare. Feed it one known-bad input and confirm that it fails. Write the smallest script that does the job, and delete a script no step calls.

## After the first version passes

### O5 — Cut what does not change behaviour

Go sentence by sentence and ask: without this line, would Claude do something different? Cut in this order:

1. Restatements of another line, a script's `--help` or a config file.
2. Explanations of things Claude knows.
3. Command-by-command detail a script can own.
4. Examples that repeat a rule already clear without them.

Keep the ordered procedure, the completion conditions, and every safety or permission rule that no code enforces yet, even when it looks redundant.

### O6 — Keep the cut only if it holds

Snapshot the passing version, then rerun the same evals on both versions under the run count and machine-load rules of E6 in `references/evaluation.md`. Decide the rule before running: keep the cut when no outcome assertion gets worse and the token cost drops. Otherwise restore the lines behind the failure.

When the evals cannot be run, say that the shorter version is untested instead of calling it better.

## When a mistake repeats

### O7 — Fix a repeated mistake at the highest level that works

When Claude makes the same mistake in two or more runs, find the cause in the transcripts, then take the first option that fits:

1. **Remove the chance:** let a script or template do that part.
2. **Catch it:** add a check that fails and names the place and the fix.
3. **Reshape the step:** fix its order or its completion condition (O2).
4. **Add a sentence:** last resort, for judgement calls only.

Prove a new check by running it on the output that had the mistake: it must fail there. Then delete the sentence it replaces. A reminder that was already in the skill and still got ignored is a sign to move up a level, not to repeat it in capitals.

## Do not over-apply

- **No word-count target.** Medium-length skills did as well as the shortest ones. The ceiling in `references/validation.md` is a limit, not a goal.
- **Examples stay for style and output format.** There they carry information that rules cannot.
- **Reasons stay when they help Claude judge a new case** (B14). Cut only reasons that change no decision.

## Evidence

Numbers are the authors' own and were not reproduced here. Use them to choose what to test, not as proof about a particular skill.

| Source | Finding | Limit | Supports |
|---|---|---|---|
| [SkillsBench](https://arxiv.org/abs/2602.12670) | Pass-rate gain by skill length: compact +19.0 points, standard +21.5, detailed +14.5, comprehensive +0.7 | Correlation; the comprehensive group has 5 tasks | O5, no word target |
| [Skill component ablation](https://arxiv.org/abs/2612.12725) | Removing the procedure delayed the first correct edit most; examples mattered least; 58–73% of test calls were dead ends where tests could not run | 12 tasks per set, bug fixing only, and most skills on the real-issue set state the fix | O3, O5 |
| [SKILL.nb](https://arxiv.org/abs/2606.08049) | Prose, code and gates together 38.4% success, prose only 33.3%, code only 31.0% | Web tasks; confidence intervals overlap | O1 |
