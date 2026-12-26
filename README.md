# my-skills

Agent Skills for Claude Code, Codex, Cursor and other agents that read `SKILL.md`.

| Skill | What it does |
|---|---|
| [`best-practice-skill-create`](skills/best-practice-skill-create/SKILL.md) | Standard for creating, reviewing and verifying Agent Skills, with a scaffold and a checker |

## Install

Install globally with the [`skills`](https://www.npmjs.com/package/skills) CLI. It copies the skill
into `~/.agents/skills` and symlinks it into agents that need their own folder (Claude Code):

```bash
npx skills add x302502/my-skills --list
npx skills add x302502/my-skills --skill best-practice-skill-create -g -y
npx skills remove best-practice-skill-create -g
```

For claude.ai, build a `.skill` file with `skill-creator`'s `package_skill.py` and upload it in
Settings → Skills.

## Layout

```
skills/<name>/   what gets installed: SKILL.md, references/, scripts/, assets/, examples/
dev/<name>/      evals/ and tests/ for that skill; stays in the repo, never installed
```

## Develop

```bash
python3 -m pip install -r skills/best-practice-skill-create/scripts/requirements.txt
python3 skills/best-practice-skill-create/scripts/check_skill.py skills/best-practice-skill-create --strict
python3 -m unittest discover -s dev/best-practice-skill-create/tests -v
```

When editing a skill, also run its cases in `dev/<name>/evals/` against the old and the new version.
For `best-practice-skill-create`: eight functional cases, plus `trigger-eval-set.json` with 20
should/should-not queries for `skill-creator`'s `run_eval.py`.
