# Example: Minimal-level skill

Most skills stop here. One file, no subdirectories.

```
commit-helper/
└── SKILL.md
```

````markdown
---
name: commit-helper
description: >
  Generates a commit message following the team's Conventional Commits convention, read from
  the staged diff. Use when a commit message is needed or to review changes before committing.
  Not for writing PR descriptions or release notes.
disable-model-invocation: true
allowed-tools: Bash(git diff *) Bash(git status *)
---

# Commit helper

## Current changes

!`git diff --staged`

## Procedure

1. Read the diff above. If it is empty, report that nothing is staged and stop.
2. Determine the type: feat, fix, chore, refactor, docs, test.
3. Determine the scope from the module touched the most.
4. Write a subject line under 72 characters, imperative mood, no trailing period.
5. Add a body if the change needs its reasoning explained.

## Output format

```
type(scope): short subject

- bullet points if explanation is needed
```

## Limits

- Never run `git commit` yourself. Only provide the message for the user to use.
- Do not guess the scope when the diff touches several modules equally — ask.
````

Points worth noting: `disable-model-invocation: true` so this example only runs when the user invokes it; proposing a message has no side effects in itself.
Because Claude never picks this skill on its own, the description carries no `Triggers:` list — it would never be matched — but it still says what the skill does and is not for, since the user reads it in the `/` menu;
`!` injects the real diff into context before Claude reads it; `allowed-tools` matches exactly
the commands in the body so no permission prompt appears.
