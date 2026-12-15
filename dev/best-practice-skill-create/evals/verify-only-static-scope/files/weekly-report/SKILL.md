---
name: weekly-report
description: >
  Builds the team's weekly status report from merged pull requests and closed Jira tickets.
  Use when someone asks for the weekly report, the Friday update or a summary of what shipped this week.
  Triggers: "weekly report", "friday update", "what did we ship this week".
---

# Weekly report

1. List the pull requests merged since last Friday with `gh pr list --state merged --search "merged:>=<date>"`.
2. Group them by the Jira epic in the branch name.
3. Fill in the format in `references/format.md`.

TODO: decide what to do when a pull request has no epic.
