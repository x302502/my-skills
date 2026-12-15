# Directory structure catalog

Compiled from a survey of real skills: the Anthropic set shipped in the runtime (`/mnt/skills/`), `anthropics/skills`, `anthropics/claude-plugins-official`, `obra/superpowers`, `warpdotdev/common-skills`. Read this file when unsure where a directory or file should go, or when reviewing a skill taken from an outside source.

## Contents

- [Tier A — recognized by the spec](#tier-a--recognized-by-the-spec)
- [Tier B — common conventions](#tier-b--common-conventions)
- [Tier C — seen in practice in large repos](#tier-c--seen-in-practice-in-large-repos)
- [Tier D — not part of a skill](#tier-d--not-part-of-a-skill)
- [Three complexity levels](#three-complexity-levels)
- [Evidence from real repos](#evidence-from-real-repos) — three loading tiers, actual line counts
- [agents/ inside a skill vs plugin-level agents/](#agents-inside-a-skill-vs-plugin-level-agents)

## Tier A — recognized by the spec

Three directories recommended by the spec. The spec allows other files/directories; linter warnings only reflect a particular configuration or convention.

| Directory | Mechanism | Contents |
|---|---|---|
| `references/` | Claude **reads** → costs context | Schemas, API docs, domain knowledge, policy, detailed workflows |
| `scripts/` | Claude **runs** → usually no need to load the source code | Deterministic code, repeated utilities |
| `assets/` | Claude **copies/adapts** → read when needed | Templates, fonts, logos, boilerplate |

## Tier B — common conventions

Allowed by the spec and widely used; resources must be referenced or used by the workflow.

| Item | Who uses it | Notes |
|---|---|---|
| `examples/` | Anthropic's plugin-dev, `internal-comms`, `paint` | Scaffolded with `mkdir -p skills/<name>/{references,examples,scripts}` |
| **Flat .md files next to SKILL.md** | `pdf` (FORMS.md, REFERENCE.md), `pdf-reading` (REFERENCE.md), `paint` (reference.md) | Alternative to `references/` when there are only 1–2 files (S3) |
| `reference/` singular | `mcp-builder` | Same role, different name — works but triggers a warning |
| `requirements.txt` | `slack-gif-creator` (root), `mcp-builder` (inside scripts/) | Python dependencies |
| `LICENSE.txt` | Nearly every Anthropic skill | Keep in the package when a license is required; not a structural error |

## Tier C — seen in practice in large repos

| Item | Who uses it | Role |
|---|---|---|
| `agents/` | `skill-creator` (analyzer.md, comparator.md, grader.md) | Subagent prompts **inside** the skill |
| Python package | `paint/paintkit/`, `slack-gif-creator/core/` | Code with `__init__.py`, importable |
| `templates/` | `algorithmic-art` | = `assets/` named after its contents |
| `themes/` + demo file | `theme-factory` | Domain data |
| `canvas-fonts/` | `canvas-design` | Fonts |
| `eval-viewer/` | `skill-creator` | Auxiliary tooling (HTML + script) |
| `evals/` | Recommended in the evaluating-skills guide | Test cases; the internal checker accepts this directory |
| Loose files of all kinds | `superpowers/writing-skills`: render-graphs.js, graphviz-conventions.dot, persuasion-principles.md | No directory at all |
| Loose prompt | `superpowers/writing-plans`: plan-document-reviewer-prompt.md | Prompt for one specific step |

## Tier D — not part of a skill

The most commonly confused. All of these are **plugin-level components**, placed at the plugin root, alongside `skills/`:

`workflows/` · `agents/` (the registrable kind) · `hooks/` · `commands/` · `output-styles/` · `themes/` · `monitors/` · `bin/` · `.mcp.json` · `.lsp.json` · `settings.json` · `.claude-plugin/plugin.json`

Only `plugin.json` belongs inside `.claude-plugin/`. Every other component directory must be at the plugin root — misplacing them is the number one cause of the "skill does not show up" error.

## Three complexity levels

**Minimal** — simple knowledge, no supporting resources. Roughly two thirds of the skills Anthropic ships fall into this level.

```
skill-name/
└── SKILL.md
```

**Standard** — recommended for most plugin skills:

```
skill-name/
├── SKILL.md
├── references/detailed-guide.md
└── examples/working-example.sh
```

**Complete** — complex domain, needs verification utilities:

```
skill-name/
├── SKILL.md
├── references/{patterns.md, advanced.md}
├── examples/{example1.sh, example2.json}
└── scripts/validate.sh
```

## Evidence from real repos

Three context-loading tiers, and the cost of each:

| Tier | Contents | When it enters context | Who pays |
|---|---|---|---|
| 1 | `name` + `description` | **Every session**, including sessions that do not use the skill | Everyone |
| 2 | SKILL.md body | On trigger; whether it stays depends on runtime/compaction | That session |
| 3 | `references/` `scripts/` `assets/` | Only when Claude actively opens them | The remaining turns that keep the content in context |

SKILL.md line counts of Anthropic skills (`wc -l` at survey time; they drift with each release, so read them as orders of magnitude):

| Skill | Lines | Notes |
|---|---|---|
| `product-self-knowledge` | 65 | Knowledge type, short + references |
| `frontend-design` | 71 | Taste type, bundles nothing |
| `import-memory` | 89 | |
| `docx` | 91 | Heavy on scripts/ |
| `xlsx` | 99 | |
| `morning` | 152 | |
| `pptx` | 241 | |
| `pdf` | 314 | Still had to split out REFERENCE.md + FORMS.md |
| `file-reading` | 372 | Router type — by nature a lookup table |
| `skill-creator` | ~500 | Sits at the 500 threshold |

The largest, skill-creator, sits right at the threshold, and it already pushed its schemas down into `references/`.

Structure survey of `/mnt/skills/`:

| Skill | Contents |
|---|---|
| `frontend-design`, `file-reading`, `brand-guidelines`, `event-planning`, `learn`, `doc-coauthoring` | SKILL.md only (+ LICENSE.txt) |
| `docx`, `pptx`, `xlsx` | SKILL.md + scripts/ |
| `pdf` | SKILL.md + FORMS.md + REFERENCE.md + scripts/ — flat .md files, no references/ directory |
| `paint` | SKILL.md + reference.md + render.py + examples/ + paintkit/ |
| `mcp-builder` | SKILL.md + reference/ (singular) + scripts/ with requirements.txt and .xml |
| `theme-factory` | SKILL.md + themes/ + theme-showcase.pdf |
| `skill-creator` | The most complex: agents/ + assets/ + eval-viewer/ + references/ + scripts/ (9 .py files) |

Conclusion: **the default is no subdirectories**. Directories grow out of real need, not pre-built scaffolding.

## agents/ inside a skill vs plugin-level agents/

Two entirely different things sharing a name:

| | `<skill>/agents/` | `<plugin>/agents/` |
|---|---|---|
| Nature | Prompt files the skill reads itself and passes to the Task tool | Subagents registered with Claude Code |
| Auto-discovery | No | Yes |
| Callable with @ | No | Yes, as `@plugin:name` |
| Frontmatter | Not needed | `name`, `description`, `model`, `tools`… |

Rule of thumb: a role shared across many projects → plugin-level `agents/`. A supporting role that only exists inside one specific procedure → `agents/` inside that skill.

`skill-creator` uses the second approach for analyzer/comparator/grader — three roles that only make sense within the skill-evaluation loop, not worth a spot in the plugin-level agent list.
