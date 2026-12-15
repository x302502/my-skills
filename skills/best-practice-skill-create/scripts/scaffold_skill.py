#!/usr/bin/env python3
"""Scaffold a new skill following the internal standard. Uses only the Python 3 standard library.

Creates only SKILL.md by default — per rule S1 (default to no subdirectories).
Add directories with --with, only when you already know they are needed.

Usage:
    python3 scripts/scaffold_skill.py <skill-name> [--dir .] [--with references,scripts,assets,examples,evals]

Examples:
    python3 scripts/scaffold_skill.py srs-lookup --with references,scripts
    python3 scripts/scaffold_skill.py commit-helper
"""

import argparse
import re
import sys
from pathlib import Path

VALID_DIRS = {"references", "scripts", "assets", "examples", "evals", "agents"}

# Templates live in assets/ so the scaffold and the documented templates cannot drift
ASSETS = Path(__file__).resolve().parent.parent / "assets"
SKILL_TEMPLATE = ASSETS / "SKILL.md.template"
RELATED_HEADING = "\n## Related files\n"

EVAL_CASE_TEMPLATE = ASSETS / "eval-case"
FIRST_CASE = "first-case"

REFERENCE_TEMPLATE = """# <Topic>

> Loaded on demand by the `{name}` skill. Do not repeat content already in SKILL.md.

## Contents

- <section 1>
- <section 2>

## <Section 1>

<Detailed content: schemas, lookup tables, business rules, edge cases.>
"""


def slug_ok(name: str) -> bool:
    return len(name) <= 64 and bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--dir", default=".")
    parser.add_argument("--with", dest="resources", default="")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 3
    name = args.name
    if not slug_ok(name):
        print(f"Invalid name: {name!r} — lowercase letters, digits, hyphens only, max 64 characters.")
        return 3
    base = Path(args.dir)
    wanted = {d.strip() for d in args.resources.split(",") if d.strip()}

    unknown = wanted - VALID_DIRS
    if unknown:
        print(f"Unrecognised directories: {', '.join(sorted(unknown))}")
        print(f"Valid: {', '.join(sorted(VALID_DIRS))}")
        return 3

    skill_dir = base / name
    if skill_dir.exists():
        print(f"Already exists: {skill_dir}")
        return 3
    skill_dir.mkdir(parents=True)

    created = []
    resources_lines = []

    if "references" in wanted:
        (skill_dir / "references").mkdir()
        (skill_dir / "references" / "guide.md").write_text(
            REFERENCE_TEMPLATE.format(name=name), encoding="utf-8"
        )
        created.append("references/guide.md")
        resources_lines.append("- `references/guide.md` — <content> · look up with `grep -n \"<pattern>\"`")

    if "scripts" in wanted:
        (skill_dir / "scripts").mkdir()
        script = skill_dir / "scripts" / "run.py"
        script.write_text(
            '#!/usr/bin/env python3\n'
            '"""<One line: what the script does.>\n\n'
            'Usage:\n'
            '    python3 run.py <arg>\n'
            '"""\n\n'
            'import sys\n\n\n'
            'def main(argv: list[str]) -> int:\n'
            '    return 0\n\n\n'
            'if __name__ == "__main__":\n'
            '    sys.exit(main(sys.argv[1:]))\n',
            encoding="utf-8",
        )
        script.chmod(0o755)
        created.append("scripts/run.py")
        resources_lines.append(
            "- `scripts/run.py` — <function> · **run**: `python3 ${CLAUDE_SKILL_DIR}/scripts/run.py <args>`"
        )

    if "assets" in wanted:
        (skill_dir / "assets").mkdir()
        (skill_dir / "assets" / "template.md").write_text(
            "# <Title>\n\n<Output frame that Claude fills in.>\n", encoding="utf-8"
        )
        created.append("assets/template.md")
        resources_lines.append("- `assets/template.md` — output frame")

    if "examples" in wanted:
        (skill_dir / "examples").mkdir()
        (skill_dir / "examples" / "sample.md").write_text(
            "# Complete example\n\n<A fully filled-in sample result.>\n", encoding="utf-8"
        )
        created.append("examples/sample.md")
        resources_lines.append("- `examples/sample.md` — sample result")

    if "evals" in wanted:
        case_dir = skill_dir / "evals" / FIRST_CASE
        for source in sorted(EVAL_CASE_TEMPLATE.rglob("*")):
            if not source.is_file():
                continue
            target = case_dir / source.relative_to(EVAL_CASE_TEMPLATE)
            target.parent.mkdir(parents=True, exist_ok=True)
            text = source.read_text(encoding="utf-8")
            target.write_text(text.replace("<skill-name>", name).replace("<case-name>", FIRST_CASE),
                              encoding="utf-8")
            created.append(target.relative_to(skill_dir).as_posix())
        resources_lines.append(f"- `evals/{FIRST_CASE}/` — first test case; rename the folder and `name` "
                               "in case.yaml after what it tests")

    if "agents" in wanted:
        (skill_dir / "agents").mkdir()
        (skill_dir / "agents" / "reviewer.md").write_text(
            "# Reviewer\n\n<Prompt for the subagent this skill spawns.>\n", encoding="utf-8"
        )
        created.append("agents/reviewer.md")
        resources_lines.append("- `agents/reviewer.md` — subagent prompt")

    # Keep the template's frame; list only the resources actually created (B7: no empty section)
    title = name.replace("-", " ").capitalize()
    text = SKILL_TEMPLATE.read_text(encoding="utf-8")
    text = text.replace('"<skill-name>"', f'"{name}"').replace("<Skill title>", title)
    text = text.split(RELATED_HEADING)[0].rstrip("\n") + "\n"
    if resources_lines:
        text += RELATED_HEADING + "\n" + "\n".join(resources_lines) + "\n"
    (skill_dir / "SKILL.md").write_text(text, encoding="utf-8")

    print(f"Created {skill_dir}/")
    print("  SKILL.md")
    for f in created:
        print(f"  {f}")
    print("\nNext steps:")
    print("  1. Fill in SKILL.md, replacing every <...>")
    print("  2. Delete any directory you do not use")
    # The checker lives next to this script, not inside the new skill
    checker = Path(__file__).resolve().parent / "check_skill.py"
    print(f"  3. python3 \"{checker}\" \"{skill_dir}\"  (fails until every <...> placeholder is filled)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, UnicodeError) as exc:
        print(f"Cannot create skill: {exc}", file=sys.stderr)
        sys.exit(3)
