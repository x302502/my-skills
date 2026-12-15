# Body and script rules — full text

Read this file when writing or reviewing the body of a SKILL.md or a bundled script, and the one-line summary in SKILL.md is not enough. Rule IDs match the summary table there.

## Contents

- [B1 — Third person in the description, imperative in the body](#b1--third-person-in-the-description-imperative-in-the-body)
- [B3 — Write only what Claude does not know](#b3--write-only-what-claude-does-not-know)
- [B4 — No duplication between SKILL.md and references](#b4--no-duplication-between-skillmd-and-references)
- [B5 — References one level deep](#b5--references-one-level-deep)
- [B6 — Reference files over 100 lines need a table of contents](#b6--reference-files-over-100-lines-need-a-table-of-contents)
- [B8 — Match freedom to the fragility of the task](#b8--match-freedom-to-the-fragility-of-the-task)
- [B9 — One default, not a list of options](#b9--one-default-not-a-list-of-options)
- [B10 — Consistent terms, no time-stamped information](#b10--consistent-terms-no-time-stamped-information)
- [B11 — Long procedures ship with a checklist](#b11--long-procedures-ship-with-a-checklist)
- [B14 — Reasons instead of dense hard commands](#b14--reasons-instead-of-dense-hard-commands)
- [C1 — Handle errors in the script](#c1--handle-errors-in-the-script)
- [C2 — No magic constants](#c2--no-magic-constants)
- [C3 — Always use forward slashes](#c3--always-use-forward-slashes)
- [C4 — Declare dependencies explicitly](#c4--declare-dependencies-explicitly)
- [C5 — MCP tools must be called by their full name](#c5--mcp-tools-must-be-called-by-their-full-name)

## B1 — Third person in the description, imperative in the body

```markdown
Read the config file first.          ← right
You should read the config file.     ← wrong
```

## B3 — Write only what Claude does not know

For each paragraph ask: does Claude really need this explanation? Is this paragraph worth its token cost?

````markdown
## Extract text from a PDF                    ← example
Use pdfplumber:
```python
import pdfplumber
with pdfplumber.open("f.pdf") as pdf:
    text = pdf.pages[0].extract_text()
```
````

The long version explaining what a PDF is, what the library is, and why pdfplumber — costs three times as much, adds nothing.

## B4 — No duplication between SKILL.md and references

One piece of information lives in one place. Prefer references unless it is truly core.

## B5 — References one level deep

When references nest, Claude may read only part of a file (previewing with `head -100`) instead of the whole thing. Every file must be linked **directly** from SKILL.md.

```
SKILL.md → advanced.md → details.md    ← WRONG
SKILL.md → advanced.md, reference.md   ← RIGHT
```

## B6 — Reference files over 100 lines need a table of contents

So Claude sees the full scope even when reading only part of the file. For files over ~10k tokens, also add a grep pattern in SKILL.md.

## B8 — Match freedom to the fragility of the task

| Level | Use when | Form |
|---|---|---|
| High | Many approaches are correct, depends on context | Prose guidance |
| Medium | A preferred pattern exists, variants accepted | Pseudocode / parameterised script |
| Low | Fragile operation, order matters | Concrete script + "do not modify the command" |

A narrow bridge over a chasm needs guardrails. An open field only needs a pointed direction.

## B9 — One default, not a list of options

"Use pdfplumber. For scanned PDFs that need OCR, use pdf2image + pytesseract" — good.
"You can use pypdf, or pdfplumber, or PyMuPDF, or..." — noise.

## B10 — Consistent terms, no time-stamped information

Pick one word and use it throughout: always "API endpoint", never a mix of "URL"/"API route"/"path".

Do not write "before August 2025 use the old API". Move old content into an "Old patterns" section inside a `<details>` tag.

## B11 — Long procedures ship with a checklist

For multi-step procedures, provide a checklist Claude can copy into its reply and tick off. Include a feedback loop: run the validator → fix errors → repeat → continue only once it passes.

## B14 — Reasons instead of dense hard commands

ALWAYS / NEVER in capitals, written over and over, is a yellow flag. Claude can reason: given the reason, it generalises to situations the author did not foresee; given a hard order, it becomes mechanical and does not adapt.

```markdown
NEVER read the whole glossary.                                 ← hard, no reason
Grep the glossary by keyword instead of reading it whole —    ← with reason
the file is 12k words; reading it all pushes the rest of the SRS out of context.
```

Legitimate exceptions, where hard is right: output formats that other tools depend on (JSON field names, report frames), fragile operations that must run in order (B8 low level). In short: hard on the *contract*, soft on the *method*.

Note on the instruction specificity metric in `validation.md`: it counts must/never against may/consider. It is a signal, not a score to maximise — a skill made of "you might consider" is weak, but a skill made of NEVER is not the goal either.

## C1 — Handle errors in the script

Scripts catch `FileNotFoundError`, `PermissionError` and have explicit fallback behaviour. Do not leave a bare `open(path).read()` and let Claude sort it out.

## C2 — No magic constants

```python
# HTTP requests usually finish within 30 seconds; longer timeout to tolerate slow networks
REQUEST_TIMEOUT = 30
```

`TIMEOUT = 47` — why 47? If the author does not know the right value, neither does Claude.

## C3 — Always use forward slashes

`scripts/helper.py`, not `scripts\helper.py`.

## C4 — Declare dependencies explicitly

List required packages in SKILL.md. The Claude API **has no network and cannot install packages at runtime**; claude.ai can install from npm/PyPI.

## C5 — MCP tools must be called by their full name

`BigQuery:bigquery_schema`, not `bigquery_schema`. Without the server prefix Claude cannot find the tool.
