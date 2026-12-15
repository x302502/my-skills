> The runtime table below is for Claude Code; check the target version before using extended features. The portable profile follows the [Agent Skills specification](https://agentskills.io/specification), with `name` and `description` required.

# Frontmatter & configuration — full reference

Read this file for details beyond the summary table in SKILL.md.

## Contents

- [Spec vs Claude Code boundary](#spec-vs-claude-code-boundary)
- [Full field table](#full-field-table)
- [Where a skill gets its command name](#where-a-skill-gets-its-command-name)
- [Substitution variables in the body](#substitution-variables-in-the-body)
- [Arguments](#arguments)
- [Dynamic context injection](#dynamic-context-injection)
- [Skill content lifecycle](#skill-content-lifecycle)
- [Listing budget](#listing-budget)
- [skillOverrides](#skilloverrides)
- [Where skills are loaded from](#where-skills-are-loaded-from)
- [Wrong frontmatter examples and how to fix them](#wrong-frontmatter-examples-and-how-to-fix-them)

## Spec vs Claude Code boundary

Which fields each distribution channel accepts is rule F1 in SKILL.md. Claude Code accepts the whole table below; an upload accepts only the 6 spec fields. Error on violation:

```
Unexpected key(s) in SKILL.md frontmatter: argument-hint.
Allowed properties are: allowed-tools, compatibility, description, license, metadata, name
```

This is a hard error, not a warning. Spec-conformant frontmatter still loads normally in Claude Code, so when in doubt, choose the spec.

Booleans accept `yes` `no` `on` `off` `1` `0` in any case, in addition to `true`/`false`.

## Full field table

Every field is optional. Only `description` is recommended.

| Field | Group | Notes |
|---|---|---|
| `name` | Identity | Display label. See [Where a skill gets its command name](#where-a-skill-gets-its-command-name) |
| `description` | Identity | Left empty → the first markdown paragraph is used |
| `when_to_use` | Identity | Appended to `description`; shared cap of 1,536 characters. **Underscores**, not hyphens |
| `paths` | Identity | Globs restricting automatic activation. Comma-separated string or YAML list |
| `disable-model-invocation` | Invocation | `true` = user-only invocation. Also blocks preloading into subagents and blocks scheduled tasks |
| `user-invocable` | Invocation | `false` = Claude-only invocation, hidden from the `/` menu |
| `allowed-tools` | Permissions | Pre-approved for the invocation turn. Does not restrict other tools. The spec form is one space-separated string; Claude Code also accepts a YAML list |
| `disallowed-tools` | Permissions | Removes tools from the pool while the skill is active |
| `model` | Execution | Values as in `/model`, or `inherit`. With `context: fork` it applies to the subagent |
| `effort` | Execution | `low` `medium` `high` `xhigh` `max` |
| `context` | Execution | `fork` = runs in an isolated subagent |
| `agent` | Execution | Subagent type when forking. Default `general-purpose` |
| `background` | Execution | Only has effect with `context: fork`. `false` = wait within the turn |
| `hooks` | Execution | Registered on invocation, run until the end of the session |
| `shell` | Execution | `bash` (default) or `powershell` |
| `argument-hint` | Arguments | Shown in autocomplete |
| `arguments` | Arguments | Names of positional arguments, for `$name` |
| `metadata` | Meta | The portable profile requires a string → string map |
| `license` | Meta | Part of the spec, not processed by Claude Code |
| `compatibility` | Meta | Part of the spec, max 500 characters |

### Invocation & context loading matrix

| Frontmatter | User invokes | Claude invokes | When it enters context |
|---|---|---|---|
| (default) | Yes | Yes | Description always present; body loaded on invocation |
| `disable-model-invocation: true` | Yes | No | Description **not** present; body loaded when the user invokes |
| `user-invocable: false` | No | Yes | Description always present; body loaded on invocation |

## Where a skill gets its command name

| Location | Command name source | Example |
|---|---|---|
| `~/.claude/skills/` or `.claude/skills/` | **Directory name** | `deploy-staging/SKILL.md` → `/deploy-staging` |
| Nested `.claude/skills/`, on name collision | Relative path + directory name | `apps/web/.claude/skills/deploy/` → `/apps/web:deploy` |
| `.claude/commands/*.md` | File name | `deploy.md` → `/deploy` |
| Plugin `skills/<dir>/` | Frontmatter `name` or directory name, namespaced by plugin | → `/my-plugin:review` |
| Plugin root `SKILL.md` | Frontmatter `name`, fallback to plugin directory name | → `/my-plugin:review` |

Common confusion: for personal/project skills, `name` does **not** change the typed command. Only plugin skills change it.

## Substitution variables in the body

| Variable | Value |
|---|---|
| `${CLAUDE_SKILL_DIR}` | Directory containing SKILL.md. Plugin skills: the skill's subdirectory, not the plugin root |
| `${CLAUDE_PLUGIN_ROOT}` | Plugin install directory. Plugin skills only |
| `${CLAUDE_PLUGIN_DATA}` | Data directory that survives updates. Plugin skills only |
| `${CLAUDE_PROJECT_DIR}` | Project root |
| `${CLAUDE_SESSION_ID}` | Current session ID |
| `${CLAUDE_EFFORT}` | `low`/`medium`/`high`/`xhigh`/`max` |

`${CLAUDE_SKILL_DIR}` and `${CLAUDE_PROJECT_DIR}` are substituted in **two places**: the markdown body and Bash rules in `allowed-tools`. Plugin skills add `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}`. Use the same variable in both places so bundled scripts run without permission prompts.

## Arguments

| Syntax | Meaning |
|---|---|
| `$ARGUMENTS` | All arguments. If absent from the body, Claude Code appends `ARGUMENTS: <value>` at the end |
| `$ARGUMENTS[N]` / `$N` | Positional argument, numbered from 0 |
| `$name` | Named argument declared in `arguments` |

Positional arguments use shell-style quoting: `/my-skill "hello world" second` → `$0` = `hello world`, `$1` = `second`.

A placeholder with no corresponding argument is kept as-is (`$N` form) or becomes an empty string (`$name` form). Escape `$` with a backslash: `\$1.00`.

Skill stacking: typing `/write-tests /fix-issue 123` loads both and passes `123` to each. Maximum 1 + 5 skills; stops at the first token that is not a user-invocable inline skill.

## Dynamic context injection

Inline: `` !`command` `` — only recognized when `!` is at the start of a line or immediately after whitespace. `` KEY=!`cmd` `` does not run.

Multi-line: open a fenced block whose opening fence is three backticks followed directly by `!`.

Behavior:

- Substitution runs **once** on the original file. Output is not rescanned for new placeholders.
- Runs in the session shell's cwd. Use `${CLAUDE_SKILL_DIR}`/`${CLAUDE_PROJECT_DIR}` for paths that need to be stable.
- Default 2-minute timeout of the Bash tool.
- stderr is merged into stdout with the `bash` shell.

**A failed command cancels the entire skill invocation**; Claude does not see the skill content that time. With `bash`, any non-zero exit code is a failure, except exit code 1 from the search/compare command group. Append `|| true` for commands expected to exit non-zero (for example a check script that exits 1 when it finds errors).

Injected commands **never prompt for permission**. If the permission check returns anything other than "allow", the invocation is cancelled. Pre-approve with `allowed-tools`; ask or deny rules still cancel regardless of `allowed-tools`.

Disable globally: `"disableSkillShellExecution": true` in settings.

## Skill content lifecycle

When a skill is invoked, its content is rendered into the conversation as a message; whether it is retained depends on compaction and the runtime. Claude Code does not re-read the file on later turns.

Practical consequences:

- State clearly which task/invocation the instructions apply to; do not turn a one-off workflow into a standing directive.
- Every line is a repeated token cost.
- `allowed-tools` grants are the opposite — they expire when the user sends the next message.
- Re-invoking a skill with identical content → only adds an "already loaded" note, no duplication. Different content (changed arguments, an inject command producing new output) → the full version is appended again.
- Auto-compaction keeps the first 5,000 tokens of each skill, with a total budget of 25,000 tokens, prioritizing the most recently invoked skills. Older skills may be dropped entirely.

If a skill "stops working" after the first turn, the content is usually still there — the model is just choosing to do otherwise. Tighten the `description` and instructions, or use a hook to enforce it.

## Listing budget

The descriptions of all skills are preloaded so Claude knows what is available. The default budget is **1% of the context window**. On overflow, Claude Code truncates descriptions starting from the least-used skill — possibly losing exactly the keyword that needs to match.

Tools:

- `/doctor` — estimates the listing cost and the skills contributing the most
- `/context` — the Skills line shows the size after the budget is applied
- `--debug` — warns when the listing exceeds the budget

Raise the budget: `skillListingBudgetFraction` (for example `0.02`) or the env var `SLASH_COMMAND_TOOL_CHAR_BUDGET`. Free up budget: set secondary skills to `name-only`. The cap per entry is 1,536 characters, adjustable with `skillListingMaxDescChars`.

## skillOverrides

Turn skills on/off from settings without editing SKILL.md — useful for checked-in skills in a shared repo.

```json
{
  "skillOverrides": {
    "legacy-context": "name-only",
    "deploy": "off"
  }
}
```

| Value | Listed for Claude | In the `/` menu |
|---|---|---|
| `on` | Name + description | Yes |
| `name-only` | Name only | Yes |
| `user-invocable-only` | Hidden | Yes |
| `off` | Hidden | Hidden |

The `/skills` menu writes it for you: select a skill, `Space` to toggle the state, `Enter` to save to `.claude/settings.local.json`. Plugin skills are **not** affected — manage them via `/plugin`.

## Where skills are loaded from

| Level | Path | Scope |
|---|---|---|
| Enterprise | Managed settings | Whole organization |
| Personal | `~/.claude/skills/<name>/SKILL.md` | Every project |
| Project | `.claude/skills/<name>/SKILL.md` | That project |
| Plugin | `<plugin>/skills/<name>/SKILL.md` | Wherever the plugin is enabled |

Name collisions: enterprise > personal > project. Plugin skills have the `plugin:skill` namespace so they do not conflict. A skill at any level overrides a bundled skill of the same name, but does not override its alias.

Project skills are loaded from `.claude/skills/` in the startup directory and **every parent directory up to the repo root**. Skills in subdirectories are **not** loaded at startup — only the first time Claude reads/edits a file in that directory.

Live change detection only applies to the text of `SKILL.md`. For a skill directory that doubles as a plugin, changes to `hooks/`, `.mcp.json`, `agents/`, `output-styles/` require `/reload-plugins`.

## Wrong frontmatter examples and how to fix them

### Custom fields at the top level

```yaml
# WRONG — category, keywords are ignored by Claude Code; claude.ai upload fails
name: idea-validator
description: ...
category: business
keywords: [idea, validation, startup]
metadata:
  author: cpp
  version: "3.0.0"
```

```yaml
# RIGHT
name: idea-validator
description: ...
metadata:
  category: business
  keywords: "idea, validation, startup"
  author: cpp
  version: "3.0.0"
```

### Redeclaring default values

```yaml
# REDUNDANT
user-invocable: true
disable-model-invocation: false
```

### Forking a skill with no task

```yaml
# WRONG — the subagent receives conventions but has no work, returns empty
name: api-conventions
description: The project's API design conventions
context: fork
```

```yaml
# RIGHT — background knowledge is for Claude to apply inline itself
name: api-conventions
description: The project's API design conventions
user-invocable: false
```

### Description written for humans, not the model

```yaml
# WEAK — no triggers, Claude does not know when to use it
description: A tool to help evaluate ideas.
```

```yaml
# ALSO WRONG — stuffed with triggers, flagged as keyword stuffing
description: Evaluate ideas. "validate idea", "should I build this",
  "is this idea any good", "compare ideas", "should I invest", "market analysis"
```

RIGHT: prose first, triggers after, anti-trigger last — the example under F5 in SKILL.md.

Keyword stuffing thresholds: see "Keyword stuffing" in `references/validation.md`.
