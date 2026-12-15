# Validate & score a skill

Read this file when reviewing a skill or setting up CI. It distinguishes the internal Python checker from the external `agent-ecosystem/skill-validator` tool. Normative rules follow the [Agent Skills specification](https://agentskills.io/specification); token thresholds and content metrics are heuristics.

## Contents

- [Token thresholds](#token-thresholds)
- [Hard errors](#hard-errors)
- [Warnings](#warnings)
- [Keyword stuffing](#keyword-stuffing)
- [Content quality metrics](#content-quality-metrics)
- [Contamination](#contamination)
- [LLM-as-judge scoring](#llm-as-judge-scoring)
- [Review checklist](#review-checklist)
- [Running the validator](#running-the-validator)
- [CI integration](#ci-integration)
- [Common anti-patterns in review](#common-anti-patterns-in-review)
- [Three places where the internal standard diverges from the validator](#three-places-where-the-internal-standard-diverges-from-the-validator)

## Token thresholds

The table below lists internal reference thresholds. The Python checker estimates by character count / 4, not with a tokenizer; Vietnamese text can deviate significantly. Do not use the estimate to draw precise conclusions about context cost.

| Scope | Warning | Error | Checked by |
|---|---|---|---|
| SKILL.md body | 5,000 tokens **or** 500 lines | — | `check_skill.py`, skill-validator |
| Each reference document (`references/`, flat `REFERENCE.md`) | 10,000 | 25,000 | `check_skill.py`, skill-validator |
| All reference documents together | 25,000 | 50,000 | `check_skill.py`, skill-validator |
| Files outside the standard structure | 25,000 | 100,000 | skill-validator only |

Text files in `assets/` (`.md .tex .py .yaml .yml .tsx .ts .jsx .sty .mplstyle .ipynb`) are counted separately because the LLM may load them into context; images and binaries are ignored. **skill-validator only.**

**Overall check** (skill-validator only): if non-standard content exceeds **10 times** the standard content and is over 25,000 tokens, this is not a skill — it is a repo with a SKILL.md file in it. Without the external tool, check these two by hand when a skill ships large assets or extra directories.

## Hard errors

These are errors, not warnings:

1. **Unclosed code fence** (three backticks or `~~~`) in SKILL.md or a reference file. The agent will misread everything after it as code — completely broken.
2. **Broken internal link**. Relative links in SKILL.md and the documents it reaches are resolved against the skill directory and checked for existence. This is a structural problem, not a network problem.
3. **Missing `name` or `description`**, or `name` in the wrong format (lowercase + digits + hyphens, 1–64 characters).
4. **`name` does not match the directory name.**
5. **Certain template placeholders in `description`**: a description that is only a marker (`TODO`, `TBD.`), or a `<…>` slot copied verbatim from `assets/SKILL.md.template`. The description is the trigger; a placeholder there means the skill was never finished. A marker that only *may* be a slot — `TODO`, `TBD`, `FIXME` or `XXX` at the start of a sentence, in brackets or before a colon, or a `{{…}}` slot — is a **warning**, because `TODO` can be the subject ("`TODO` comments are grouped by owner") and `{{…}}` can be Handlebars or a GitHub Actions expression; it still fails `--strict`.
6. **`<` or `>` in `description` on the portable profile** — tags, slots and comparison signs alike. skill-creator's `quick_validate`, which `package_skill.py` runs, rejects any angle bracket, and the Skills API rejects XML tags. Write "under 5 MB", not "< 5 MB". On claude-code, the scaffold's own slots stay errors (rule 5); other tag- or slot-like markup (`<b>`, `<PR number>`, `"<name>"`) is a warning, since it may be usage syntax; comparison signs pass.
7. **`allowed-tools` that is not one space-separated string on the portable profile.** Claude Code also accepts a YAML list of strings.
8. **`anthropic` or `claude` in `name` on the portable profile.** The Skills API and claude.ai reject these words; on the claude-code profile it is a warning.

Placeholders in the body or in reference documents are a **warning**. "Clean" means the checker found nothing it can detect — it does not mean the skill is finished; the evals decide that.

## Warnings

**Directory name outside the internal convention** — the checker accepts `scripts/`, `references/`, `assets/`, `examples/`, `evals/`, `agents/`, `tests/`. Other names are only a warning to review; the spec still allows them.

**Documents at the skill root** — the checker suggests reviewing `README.md`, `CHANGELOG.md`; keep the license in the package when needed. `AGENTS.md` has its own warning: it is repo-level agent configuration, not skill content.

**Scope of the internal Python checker**

- Parses YAML with PyYAML, rejects duplicate keys and checks data types.
- `--profile=portable` by default: checks the 6 spec fields and the reserved words in `name`; `--profile=claude-code` allows the extended fields and only warns on reserved words.
- Flags unfilled placeholders outside code: `<…>` slots (HTML tags such as `<details>` and autolinks are ignored) `{{…}}` slots, the words `TODO`, `TBD`, `FIXME`, `XXX` and a lowercase `todo:`. Write illustrative slots inside backticks so they are not flagged.
- Measures flat upper-case reference documents at the skill root (`REFERENCE.md`, `FORMS.md`, rule S3) like files in `references/`: token thresholds and table of contents. A table of contents is a heading named `Contents`, `Table of contents` or `TOC`.
- Checks Markdown links to internal files (ignoring anchors when checking file existence). Inline paths are only followed for files that exist, to avoid mistaking illustrative names for broken links.
- Follows Markdown references transitively; warns about documents not pointed to and indirect references. Does not treat examples/templates as instructional documents.
- Does not analyze Python imports, asset dependencies, or verify anchors. Check these with test scripts and review.
- Accepts `examples/`, `evals/`, `agents/`, `tests/`. `--allow-dirs` only silences the directory-name warning; it does not skip the link/orphaned-document checks.
- Checks backtick and tilde fences by type and length. Use four backticks to wrap an example containing three backticks.

```bash
python3 -m pip install -r skills/best-practice-skill-create/scripts/requirements.txt
python3 skills/best-practice-skill-create/scripts/check_skill.py skills/best-practice-skill-create --strict
python3 -m unittest discover -s dev/best-practice-skill-create/tests -v
```

The content analysis, tokenizer, Python import and LLM scoring features below belong to the external tool; the Python checker does not implement them.

## Keyword stuffing

Two rules:

1. A description with **≥5 quoted strings** is flagged when the surrounding prose has **fewer words than the number of strings**.
2. A description with **≥8 short fragments in list-like runs** (after removing quoted strings, in any quote style: `"…"`, `'…'`, `“…”`) is treated as a keyword list. `check_skill.py` reads the description with line breaks as spaces, so `|` and `>` blocks behave the same, and splits it into sentences at a sentence-ending period, `:`, a dash or a parenthesis. Inside a sentence a run is **5 or more** short fragments separated by `;`, by commas (`,` `，` `、`), or by slashes (5 or more parts, as in `pdf/docx/xlsx/pptx/csv`; a path after "in", "under", "at", "from" or "into" is not counted). A description of 10 words or more with no punctuation at all is a keyword list too. No word list is used, so prose in any language is judged by its punctuation and fragment lengths alone. With 6 or more fragments, the first and the last may be long ("handles files such as pdf, docx, … and many other formats"). A short fragment has 4 words or fewer, or at most 3 characters of CJK text. Natural enumerations ("x, y, or z") stay under the run size, so prose that lists several of them is not counted.

Accepted pattern: one sentence of real prose, **then** the list of additional triggers in the form `Triggers: "a", "b"`.

This is where it clashes with skill-creator's "write a pushy description" advice. The solution is to put triggers **after** the prose, not to drop the triggers.

## Content quality metrics

Computed for SKILL.md and the markdown files in `references/`:

| Metric | Meaning |
|---|---|
| Word count | Total number of words |
| Code block ratio | Proportion of code blocks |
| Imperative ratio | Proportion of sentences starting with an imperative verb (use, run, create, configure…) |
| Strong markers | Count of directive words: must, always, never, required, ensure |
| Weak markers | Count of suggestive words: may, consider, could, optional, suggested |
| **Instruction specificity** | `strong / (strong + weak)` — directive level relative to suggestion |
| **Information density** | `code_block_ratio × 0.5 + imperative_ratio × 0.5` |
| Section count | H2 headers and above |

There is no pass/fail threshold for this group — they are signals. Low instruction specificity means the skill is all "may", "consider" — Claude will not treat it as binding.

But **do not maximize it**. The skill-creator documentation says the opposite: catching yourself writing dense ALWAYS/NEVER is a yellow flag, because Claude generalizes better from reasons than from commands. The two sources reconcile: be hard on the *contract* (output format, fragile operation order), soft on the *how*. See rule B14.

## Contamination

Detects skills with code examples in multiple languages, which cause out-of-context code generation.

A 3-factor formula, capped at 1.0:

- Multi-interface tool (0.3): tools with many language bindings — MongoDB, AWS, Docker, Kubernetes, Redis
- Language mismatch (0.4): code blocks belonging to different application-language groups. Auxiliary groups (shell, config, query, markup) are excluded because they do not cause syntax confusion
- Scope breadth (0.3): number of different technology groups mentioned

Levels: high ≥0.5 · medium ≥0.2 · low <0.2.

For an internal set with a single-language codebase this metric matters little. It is worth attention if the skill covers multi-binding tools.

## LLM-as-judge scoring

**SKILL.md — 6 dimensions, each 1–5:**

| Dimension | Question |
|---|---|
| Clarity | Are the instructions clear and unambiguous? |
| Actionability | Can the agent follow them step by step? |
| Token Efficiency | Does every token earn its place in context? |
| Scope Discipline | Does it stick to the stated purpose? |
| Directive Precision | Does it use precise directives (must/always/never) or vague suggestions? |
| **Novelty** | How much goes beyond what the LLM already knows from training? |

**Reference files — 5 dimensions:** Clarity, Token Efficiency, Novelty, **Instructional Value** (are there concrete examples that can be applied immediately), **Skill Relevance** (does every item serve the purpose of the parent skill).

### How to use novelty

Novelty is a signal for prioritizing useful information, not proof of effectiveness. Measure value with a baseline and task results; familiar knowledge can still help consistent execution.

When novelty ≥3, the validator makes an extra call to point out which details are new — internal APIs, custom conventions, unpublished workflows — so the reviewer can fact-check with focus.

Applied to the plugin set: a skill containing an internal documentation map, its own glossary, the system's business conventions → high novelty, keep. A skill like "how to write good unit tests" → low novelty, consider dropping.

## Review checklist

**Structure**
- [ ] SKILL.md exists, YAML frontmatter is valid
- [ ] `name` matches the directory name and follows the hyphen rules; also apply the naming rules of the target runtime
- [ ] File names are kebab-case, or follow their language's convention by extension (S7)
- [ ] No empty directories or unused resources; directory names outside the convention are not a spec error
- [ ] Documents and license are kept according to distribution needs; do not delete them just to silence warnings
- [ ] Documents are clearly referenced; scripts/assets have a caller or a specific purpose
- [ ] No unclosed code fences
- [ ] No broken internal links

**Frontmatter**
- [ ] A profile has been chosen (Claude Code-only or the 6 spec fields)
- [ ] Custom fields live in `metadata`; the portable profile uses string values
- [ ] No fields declared with their default values
- [ ] Description: prose first, triggers after; no keyword stuffing
- [ ] Description + when_to_use under 1,536 characters, main use case first

**Body**
- [ ] Under 500 lines and 5,000 tokens
- [ ] Imperative mood, no second person
- [ ] References only one level deep from SKILL.md
- [ ] Reference files over 100 lines have a table of contents
- [ ] No duplication between SKILL.md and references
- [ ] No time-stamped information outside the "old patterns" section
- [ ] Consistent terminology
- [ ] State clearly which scripts to **run** and which files to **read**

**Scripts**
- [ ] Handle errors themselves, do not push them to Claude
- [ ] No magic constants
- [ ] Paths use forward slashes
- [ ] Dependencies are listed and available in the target environment
- [ ] MCP tools are called with the full `Server:tool` name

**Tests** (standard and done criteria: `references/evaluation.md`)
- [ ] At least 3 case folders in `evals/`, each with an outcome assertion the baseline fails
- [ ] Baseline measured (no skill for a new skill, `old_skill` snapshot for a change)
- [ ] Trigger set run through `run_eval.py`; held-out accuracy ≥ 80%
- [ ] Tested on the models that will be used
- [ ] Run `/doctor` to see the listing cost

## Running the validator

Install (either one):

```bash
brew tap agent-ecosystem/tap && brew install skill-validator
# or
go install github.com/agent-ecosystem/skill-validator/cmd/skill-validator@latest
```

Commands by development phase:

| Phase | Command | Answers the question |
|---|---|---|
| Scaffolding | `validate structure` | Does it follow the spec and can agents use it? |
| Writing content | `analyze content` | How good are the instructions? |
| Adding examples | `analyze contamination` | Does it cause cross-language noise? |
| Review | `validate links` | Are external links still alive? |
| Scoring | `score evaluate` | How does the LLM rate this skill? |
| Before publishing | `check` | Run everything except LLM scoring |

Exit codes: `0` clean · `1` has errors · `2` has warnings · `3` CLI error.

Commonly used flags for the internal set:

```bash
skill-validator check --allow-dirs=evals,agents --strict skills/
```

`--strict` turns warnings into errors. `--allow-dirs` accepts non-standard directories. `--allow-flat-layouts` allows files directly at the skill root. `--skip-orphans` silences orphaned-file warnings.

If the path does not contain SKILL.md but subdirectories do, the validator detects them automatically and checks each skill separately.

LLM scoring needs no API key if you are logged in to the Claude CLI:

```bash
skill-validator score evaluate --provider claude-cli skills/srs-lookup/
```

Results are cached in `.score_cache/` inside the skill directory. Review without spending API calls: `score report --compare`.

## CI integration

```yaml
name: Validate Skills
on:
  pull_request:
    paths: ["skills/**"]
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: brew install agent-ecosystem/tap/skill-validator
      - run: |
          skill-validator check --strict --emit-annotations skills/
          skill-validator check --strict -o markdown skills/ >> "$GITHUB_STEP_SUMMARY"
```

`--emit-annotations` attaches errors/warnings to the exact lines in the PR diff. Separate published skills (use `--strict`) from draft skills (no `--strict`, warnings do not block merge).

A pre-commit hook is available:

```yaml
repos:
  - repo: https://github.com/agent-ecosystem/skill-validator
    rev: v0.5.0
    hooks:
      - id: skill-validator-claude
```

The repo also has `examples/review-skill` — an Agent Skill that guides the agent through the full review process. Copy it into the skills directory so developers can self-review before opening a PR.

## Common anti-patterns in review

| Anti-pattern | Why it breaks | Replace with |
|---|---|---|
| Description only describes functionality | Cannot trigger | Add context, phrases, file extensions, anti-triggers |
| "When to use" guidance sits in the body | Body loads after triggering — too late | Move it all up to the description |
| Stuffing all documentation into SKILL.md | Burns context on every trigger | Push it down to `references/`, with read conditions |
| Dense MUST/NEVER | Claude acts mechanically, does not adapt | Explain the reasons; be hard only on the contract |
| Skill describing a deterministic task step by step | Slow, error-prone, Claude rewrites the helper itself | Bundle a script |
| Fixing the skill to fit exactly 3 test cases | Does not generalize | Fix at the level of principles |
| Forcing assertions on a subjective skill | Scores the wrong focus | Qualitative evaluation |
| Skipping the baseline | Unknown whether the skill helps or just costs context | Always run the with/without pair |
| Overly broad triggers | Jumps in on ordinary questions too | Add anti-triggers, or `disable-model-invocation` |
| Testing with prompts that are too light | Claude can do it alone, does not look up the skill | Heavy prompts, like real users |

## Three places where the internal standard diverges from the validator

1. **License:** keep `LICENSE.txt` when distribution requires it; the spec allows it. Do not modify the license to satisfy a linter warning.
2. **Optional directories:** the spec allows other directories; `--allow-dirs` is linter configuration, it does not determine whether the runtime can load them.
3. **Table of contents:** the team uses 100 lines as a suggested threshold; it is not a validity condition of the spec.
