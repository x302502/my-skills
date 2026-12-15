# Example: Complete-level skill

Complex domain, with reference documents and a verification script.

```
srs-lookup/
├── SKILL.md
├── references/
│   ├── doc-map.md          map module ↔ document ↔ version
│   ├── glossary-jp-en.md   terminology; large file, grep instead of reading it all
│   └── conflict-rules.md   precedence rules when code and documents conflict
├── scripts/
│   ├── extract_docs.py     extract text from .docx/.xlsx/.pdf
│   └── validate_report.py  check the report format
├── assets/
│   └── qa-report.md        report template
└── evals/
    ├── answers-from-code-when-docs-conflict/   prompt.md, case.yaml, graders/
    └── trigger-eval-set.json
```

The "Related files" section in SKILL.md:

```markdown
## Related files

### Always read
- `references/doc-map.md` — map module ↔ document ↔ version

### Read when needed
- `references/conflict-rules.md` — when code and documents are found to conflict
- `references/glossary-jp-en.md` — JP/EN terminology. Large file: `grep -n "<keyword>"`, do not read it whole

### Script
- `scripts/extract_docs.py` — **run**: `python3 ${CLAUDE_SKILL_DIR}/scripts/extract_docs.py <file>`
- `scripts/validate_report.py` — **run** after building the report, fix errors and run again until it passes

### Output template
- `assets/qa-report.md` — copy and fill in
```

Three lessons worth learning:

1. Separate **always read** from **read when needed** — Claude does not load extra.
2. Large files come with grep instructions right where they are pointed to.
3. `validate_report.py` creates a feedback loop: build → check → fix → check again.
