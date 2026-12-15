#!/usr/bin/env python3
"""Check a skill against the internal standard. Requires PyYAML; install from scripts/requirements.txt.

Runs every check that needs no external binary: directory layout, frontmatter,
code fences, internal links, orphaned files, line counts and estimated tokens.

Usage:
    python3 scripts/check_skill.py <skill-path> [--strict] [--profile=portable|claude-code]
                                   [--allow-dirs=a,b] [--ignore-names=glob,glob]

Exit codes:
    0  clean: zero errors, zero warnings
    1  errors found
    2  warnings only
    3  usage error (bad path, missing argument)
"""

import argparse
import fnmatch
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

try:
    import yaml
except ImportError:
    print("PyYAML missing. Install with python3 -m pip install -r scripts/requirements.txt", file=sys.stderr)
    raise SystemExit(3)

SPEC_DIRS = {"scripts", "references", "assets"}
CONVENTION_DIRS = {"examples", "evals", "agents", "tests"}
HUMAN_FILES = {"README.md", "CHANGELOG.md", "AGENTS.md"}
SPEC_FRONTMATTER = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}

# S7: file-name style by extension; anything not listed is kebab-case
KEBAB = ("kebab-case", r"[a-z0-9]+(?:-[a-z0-9]+)*")
SNAKE = ("snake_case", r"_?[a-z0-9]+(?:_[a-z0-9]+)*")  # a leading _ marks a private module
PASCAL = ("PascalCase", r"[A-Z][A-Za-z0-9]*")
VERB_NOUN = ("Verb-Noun PascalCase", r"[A-Z][A-Za-z0-9]*-[A-Z][A-Za-z0-9]*")
NAME_STYLE_BY_EXT = {
    ".py": SNAKE, ".rb": SNAKE, ".rs": SNAKE, ".go": SNAKE,
    ".java": PASCAL, ".kt": PASCAL, ".cs": PASCAL, ".swift": PASCAL,
    ".ps1": VERB_NOUN,
}
# Names a tool or a format fixes; S7 does not apply to them
FIXED_NAMES = {"SKILL.md", "Makefile", "Dockerfile", "__init__.py", "__main__.py", "conftest.py",
               "Cargo.toml", "Cargo.lock", "Gemfile", "Gemfile.lock", "Rakefile", "Pipfile",
               "Pipfile.lock", "Procfile", "Brewfile", "Justfile", "Vagrantfile", "CMakeLists.txt",
               "go.mod", "go.sum", "Package.swift", "CODEOWNERS", "NOTICE"}
# assets/ holds files that go into output unread (fonts, OOXML parts, templates); their
# names are set by the format or by whoever ships them, so S7 skips the whole tree
NAME_CHECK_SKIPS_DIRS = {"assets"}
# S3: flat reference documents at the skill root use upper-case names (REFERENCE.md, FORMS.md)
FLAT_DOC = re.compile(r"[A-Z][A-Z0-9]*(?:[-_][A-Z0-9]+)*\.md")
RESERVED_NAME_WORDS = ("anthropic", "claude")
# Unfilled template slots: <describe this>, <skill-name>, TODO. HTML tags are not slots.
PLACEHOLDER_WORD = re.compile(r"\b(?:TODO|TBD|FIXME|XXX)\b|\btodo:")
# A description that is nothing but a marker ("TODO", "TBD.") was never written: an error.
DESC_BARE_MARKER = re.compile(r"\A\s*[\[(]?\s*(?:TODO|TBD|FIXME|XXX)\s*[\])]?\s*[.:!]?\s*\Z", re.I)
# A marker at the start of a sentence, in brackets or before a colon may be a slot, but TODO
# can also be the subject ("TODO comments are…", "(TODO, FIXME, XXX)"): only a warning.
DESC_PLACEHOLDER_WORD = re.compile(
    r"(?:\A|[.!?]\s)\s*(?:TODO|TBD|FIXME|XXX)\b|[\[(]\s*(?:TODO|TBD|FIXME|XXX)\b"
    r"|\b(?:TODO|TBD|FIXME|XXX)\s*:|\btodo:")
ANGLE_SLOT = re.compile(r"<([^\s<>/!][^<>\n]*)>")
MUSTACHE_SLOT = re.compile(r"\{\{[^{}\n]+\}\}")
# A tag starts with a letter right after < (or </), so "< 2 MB … > 10 GB" is not a tag
XML_TAG = re.compile(r"</?[A-Za-z][\w:.-]*(?:\s[^<>\n]*)?/?>")
# Trigger phrases in any quote style: "x", 'x', “x”, ‘x’ (an apostrophe inside a word is not a quote)
QUOTED = re.compile(r'"[^"\n]+"|“[^”\n]+”|‘[^’\n]+’|(?<!\w)\'[^\'\n]+\'(?!\w)')
# Keyword list: one run of at least LIST_MIN_PARTS short fragments. Natural enumerations
# ("x, y, or z") stay under it. With LIST_LONG_ENDS_MIN_PARTS or more, the first and the
# last fragment may be long ("handles files such as pdf, docx, … and many other formats").
LIST_MIN_PARTS = 5
LIST_LONG_ENDS_MIN_PARTS = 6
KEYWORD_LIST_WARN = 8
# Space-separated dump: a description of this many words with no punctuation at all
BARE_RUN_MIN = 10
# Slash run: pdf/docx/xlsx/pptx/csv; a path after "in src/app/…" is not a list
SLASH_RUN = re.compile(r"(?<!\bin )(?<!\bunder )(?<!\bat )(?<!\bfrom )(?<!\binto )(?<![./~\w])\w+(?:/\w+){4,}(?![/\w])")
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
HTML_TAGS = {"a", "b", "br", "code", "details", "div", "em", "hr", "i", "img", "kbd", "li", "ol",
             "p", "pre", "span", "strong", "sub", "summary", "sup", "table", "td", "th", "tr", "ul"}
# Fences may be indented: a fence nested in a list item sits deeper than 3 spaces
FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")
INLINE_CODE = re.compile(r"``[^`\n]+``|`[^`\n]+`")
REF_DEFINITION = re.compile(r"^[ \t]*\[([^\]\n^][^\]\n]*)\]:[ \t]*(<[^>\n]*>|\S+)[ \t]*.*$", re.M)
REF_USE = re.compile(r"\[([^\]\n]+)\]\[([^\]\n]*)\]|\[([^\]\n]+)\](?![\[(:])")
TOC_HEADING = re.compile(r"^#{1,3}[ \t]+(?:table of contents|contents|toc)[ \t]*$", re.I | re.M)

# SKILL.md body: warn when these thresholds are exceeded
MAX_BODY_LINES = 500
MAX_BODY_TOKENS = 5_000
REF_WARN_TOKENS = 10_000
REF_ERROR_TOKENS = 25_000
REFS_TOTAL_WARN = 25_000
REFS_TOTAL_ERROR = 50_000
TOC_MIN_LINES = 100

errors: list[str] = []
warnings: list[str] = []
infos: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def info(msg: str) -> None:
    infos.append(msg)


def est_tokens(text: str) -> int:
    """Estimate tokens. Roughly 4 characters per token — good enough for threshold checks."""
    return len(text) // 4


class UniqueKeyLoader(yaml.SafeLoader):
    """Reject duplicate keys instead of silently accepting the last value."""


def unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str) or key in result:
            raise yaml.constructor.ConstructorError(
                None, None, "mapping keys must be unique strings", key_node.start_mark
            )
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping
)


def split_frontmatter(text: str) -> tuple[dict, str]:
    match = re.match(r"\A---[ \t]*\r?\n(.*?)^---[ \t]*(?:\r?\n|$)", text, re.M | re.S)
    if not match:
        return {}, text
    try:
        fields = yaml.load(match.group(1), Loader=UniqueKeyLoader)
    except yaml.YAMLError as exc:
        err(f"SKILL.md: invalid YAML: {exc}")
        return {}, text[match.end():]
    if not isinstance(fields, dict):
        err("SKILL.md: frontmatter must be a mapping")
        return {}, text[match.end():]
    return fields, text[match.end():]


def check_fences(path: Path, text: str) -> None:
    opened = None
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if not match:
            continue
        marker, tail = match.groups()
        if opened is None:
            if marker[0] == "`" and "`" in tail:
                continue
            opened = (marker[0], len(marker), number)
        elif marker[0] == opened[0] and len(marker) >= opened[1] and not tail.strip():
            opened = None
    if opened:
        err(f"{path}:{opened[2]}: unclosed code fence")


def check_frontmatter(fields: dict, skill_dir: Path, profile: str = "portable") -> None:
    if not fields:
        err("SKILL.md: no YAML frontmatter")
        return

    name = fields.get("name")
    if not isinstance(name, str) or not name:
        err("SKILL.md: `name` must be a non-empty string")
    else:
        if len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            err(f"SKILL.md: invalid `name`: {name!r} (lowercase, digits, hyphens, ≤64)")
        if name != skill_dir.name:
            err(f"SKILL.md: `name` ({name}) does not match directory name ({skill_dir.name})")
        # The Skills API and claude.ai reject these words; Claude Code loads them but the
        # authoring guide still advises against them, so it is only a warning there.
        for reserved in RESERVED_NAME_WORDS:
            if reserved in name.lower():
                message = f"SKILL.md: `name` contains reserved word {reserved!r}"
                if profile == "portable":
                    err(message + " (rejected by the Skills API and claude.ai)")
                else:
                    warn(message + " (avoid; it fails if the skill is ever uploaded)")

    desc = fields.get("description", "")
    if not isinstance(desc, str) or not desc.strip():
        err("SKILL.md: `description` must be a non-empty string")
    else:
        if len(desc) > 1024:
            err(f"SKILL.md: `description` is {len(desc)} characters, max 1024")
        check_description_markup(desc, profile)
        quoted = QUOTED.findall(desc)
        prose = QUOTED.sub("", desc)
        # Count only tokens with a letter or digit: the commas left between removed
        # quoted strings are not prose words.
        prose_words = sum(1 for word in prose.split() if re.search(r"\w", word))
        if len(quoted) >= 5 and prose_words < len(quoted):
            warn(
                f"SKILL.md: suspected keyword stuffing — {len(quoted)} quoted strings "
                f"but only {prose_words} prose words. Write one prose sentence first, "
                f"then the Triggers list"
            )
        segments = keyword_list_fragments(prose)
        if len(segments) >= KEYWORD_LIST_WARN:
            warn(f"SKILL.md: suspected keyword list — {len(segments)} short fragments "
                 f"in list-like runs: {', '.join(segments[:8])} …")

    for key, limit in (("compatibility", 500), ("license", None)):
        if key in fields and (not isinstance(fields[key], str) or not fields[key].strip()
                              or (limit and len(fields[key]) > limit)):
            err(f"SKILL.md: `{key}` must be a non-empty string" + (f", max {limit} characters" if limit else ""))
    if "allowed-tools" in fields:
        tools = fields["allowed-tools"]
        as_list = (isinstance(tools, list) and bool(tools)
                   and all(isinstance(t, str) and t.strip() for t in tools))
        if as_list and profile == "portable":
            err("SKILL.md: `allowed-tools` must be one space-separated string on the portable profile; "
                "a YAML list works only in Claude Code")
        elif not as_list and (not isinstance(tools, str) or not tools.strip()):
            err("SKILL.md: `allowed-tools` must be a non-empty string"
                + (" or a list of strings" if profile == "claude-code" else ""))
    if "metadata" in fields:
        meta = fields["metadata"]
        if not isinstance(meta, dict) or any(not isinstance(v, str) for v in meta.values()):
            err("SKILL.md: `metadata` must be a string → string mapping")
    extra = set(fields) - SPEC_FRONTMATTER
    if extra:
        message = f"SKILL.md: fields outside the portable profile: {', '.join(sorted(extra))}"
        if profile == "portable":
            err(message)
        else:
            info(message + "; check support in the target Claude Code version")


def template_slots() -> set[str]:
    """The `<…>` slots of the description in assets/SKILL.md.template, as the scaffold writes them."""
    template = Path(__file__).resolve().parent.parent / "assets" / "SKILL.md.template"
    try:
        fields, _ = split_frontmatter(template.read_text(encoding="utf-8"))
    except OSError:
        return set()
    desc = fields.get("description") if isinstance(fields, dict) else None
    return {f"<{m.strip()}>" for m in ANGLE_SLOT.findall(desc)} if isinstance(desc, str) else set()


def check_description_markup(desc: str, profile: str) -> None:
    """One rule for <, >, {{slots}} and TODO markers in the description.

    Errors only where the description is certainly unfinished: a description that is only a
    marker (`TODO`), or a slot copied verbatim from assets/SKILL.md.template. Every other
    marker or slot is ambiguous — TODO can be the subject, `<PR number>` can be usage syntax,
    `{{name}}` can be Handlebars or `${{ github.event }}` — so it is a warning, which still
    fails --strict.

    Separately, skill-creator's quick_validate, and so package_skill.py, rejects any < or > in
    the description, and the Skills API rejects XML tags: on the portable profile every angle
    bracket is an error. Claude Code loads them, so there slot- or tag-like markup only warns.
    """
    slots = [f"<{m.strip()}>" for m in ANGLE_SLOT.findall(desc) if not m[0].isdigit()]
    unfinished = [m for m in slots if m in template_slots()]
    if DESC_BARE_MARKER.match(desc):
        unfinished.append(desc.strip())
    if unfinished:
        err(f"SKILL.md: `description` still has template placeholders: {', '.join(dict.fromkeys(unfinished))}")
    markers = [] if DESC_BARE_MARKER.match(desc) else list(dict.fromkeys(
        [re.search(r"TODO|TBD|FIXME|XXX|todo", m.group()).group() for m in DESC_PLACEHOLDER_WORD.finditer(desc)]
        + MUSTACHE_SLOT.findall(desc)))
    if markers:
        warn(f"SKILL.md: `description` may have unfilled placeholders: {', '.join(markers)} "
             f"(fine if the skill is about such markers or template syntax; reword to silence)")
    if "<" not in desc and ">" not in desc:
        return
    # "<5 MB … >" is a comparison; a slot starts with a letter
    marks = list(dict.fromkeys(XML_TAG.findall(desc) + slots))
    shown = ", ".join(m if len(m) <= 40 else m[:37] + "…>" for m in marks)
    if profile == "portable":
        detail = f"template placeholders or tags: {shown}" if marks else "comparison signs"
        err(f"SKILL.md: `description` contains < or > ({detail}); quick_validate and "
            f"package_skill.py reject any angle bracket. Write 'under 5 MB', not '< 5 MB'")
    else:
        rest = [m for m in marks if m not in unfinished]
        if rest:
            warn(f"SKILL.md: `description` contains tag- or slot-like markup: "
                 f"{', '.join(m if len(m) <= 40 else m[:37] + '…>' for m in rest)} "
                 f"(an unfilled slot? it also fails if the skill is ever uploaded)")


def check_structure(skill_dir: Path, allow_dirs: set[str]) -> None:
    for child in sorted(skill_dir.iterdir()):
        if child.name.startswith("."):
            continue
        if child.is_dir():
            if child.name in SPEC_DIRS | CONVENTION_DIRS | allow_dirs:
                continue
            count = sum(1 for _ in child.rglob("*") if _.is_file())
            warn(f"internal convention: review directory {child.name}/ ({count} files); the spec allows it")
        elif child.name in HUMAN_FILES:
            warn(f"{child.name} is a human-only file and should not live in the skill — put it at plugin level")

    # B5: documents Claude reads stay shallow. scripts/ may hold a package and assets/
    # may hold a template tree copied as a whole, so only references/ is checked.
    target = skill_dir / "references"
    if target.is_dir():
        for f in target.rglob("*"):
            if f.is_file() and len(f.relative_to(target).parts) > 2:
                warn(f"deep nesting: {f.relative_to(skill_dir)}")


def check_file_names(skill_dir: Path, ignore: list[str]) -> None:
    for f in sorted(skill_dir.rglob("*")):
        rel = f.relative_to(skill_dir)
        if not f.is_file() or any(p.startswith(".") or p == "__pycache__" for p in rel.parts):
            continue
        if rel.parts[0] in NAME_CHECK_SKIPS_DIRS or any(fnmatch.fnmatch(rel.as_posix(), g) for g in ignore):
            continue
        name = f.name
        if (name in FIXED_NAMES | HUMAN_FILES or name.startswith(("SKILL.md.", "LICENSE"))):
            continue
        if len(rel.parts) == 1 and FLAT_DOC.fullmatch(name):
            continue  # S3 flat reference document
        style, pattern = NAME_STYLE_BY_EXT.get(f.suffix, KEBAB)
        if not re.fullmatch(pattern, name.split(".", 1)[0]):
            warn(f"file name {rel.as_posix()}: expected {style} for {f.suffix or 'no extension'} (S7)")


def without_fenced_code(text: str) -> str:
    opened = None
    lines = []
    for line in text.splitlines():
        match = FENCE.match(line)
        if match:
            marker, tail = match.groups()
            if opened is None:
                if marker[0] != "`" or "`" not in tail:
                    opened = (marker[0], len(marker))
                    continue
            elif marker[0] == opened[0] and len(marker) >= opened[1] and not tail.strip():
                opened = None
                continue
        if opened is None:
            lines.append(line)
    return "\n".join(lines)


def is_short_fragment(fragment: str) -> bool:
    """A keyword, not a phrase: at most 4 words, or at most 3 characters of CJK text."""
    if CJK.search(fragment) and len(fragment.split()) <= 1:
        return len(fragment.strip("，、。 ")) <= 3
    return len(fragment.split()) <= 4


def is_list_run(parts: list[str]) -> bool:
    if len(parts) < LIST_MIN_PARTS:
        return False
    short = [is_short_fragment(p) for p in parts]
    return all(short) or (len(parts) >= LIST_LONG_ENDS_MIN_PARTS and all(short[1:-1]))


def keyword_list_fragments(prose: str) -> list[str]:
    """Fragments of keyword-list runs in a description with the quoted triggers removed.

    A sentence ends at a sentence-ending period, `:`, a dash or a parenthesis; line breaks
    are spaces, so a literal block (`|`) reads like a folded one (`>`). Inside a sentence a
    run is LIST_MIN_PARTS or more short fragments separated by `;`, by commas (`,` `，` `、`),
    by slashes (`pdf/docx/xlsx/pptx/csv`, not a path after "in" or "under"). A description that
    is BARE_RUN_MIN words or more with no punctuation at all is a list too. Natural enumerations ("x, y, or z") stay under the run size,
    so a prose description listing several of them is not flagged.
    """
    fragments = []
    text = re.sub(r"\s+", " ", prose)
    for sentence in re.split(r"\.(?=\s|$)|[:()—。！？]", text):
        pieces = [p.strip() for p in re.split(r"[;；]", sentence) if p.strip()]
        if is_list_run(pieces):
            fragments += pieces
            continue
        for piece in pieces:
            parts = [p.strip() for p in re.split(r"[,，、]", piece) if p.strip()]
            if is_list_run(parts):
                fragments += parts
        for run in SLASH_RUN.findall(sentence):
            fragments += run.split("/")
    # Words and nothing else: no sentence, no comma, no colon anywhere
    words = text.split()
    if len(words) >= BARE_RUN_MIN and not re.search(r"[.,;:!?()—。，、；：]", text):
        fragments += words
    return fragments


def placeholders(text: str) -> list[str]:
    """Unfilled template slots outside code: `<one sentence…>`, `<skill-name>`, TODO/TBD/FIXME."""
    # Inline code may wrap onto the next line inside a paragraph, but not past a blank line
    text = re.sub(r"`(?:[^`\n]|\n(?![ \t]*\n))+`", "", without_fenced_code(text))
    found = []
    for match in ANGLE_SLOT.finditer(text):
        inner = match.group(1).strip()
        if inner.startswith(("http://", "https://", "mailto:")) or "@" in inner:
            continue  # autolink
        if re.search(r"\]\(\s*$|\]:[ \t]*$", text[max(0, match.start() - 4):match.start()]):
            continue  # link destination in <…>: [text](<my guide.md>)
        first = inner.split()[0].rstrip("/")
        if first in HTML_TAGS and (len(inner.split()) == 1 or "=" in inner):
            continue  # real HTML such as <details> or <img src="…">
        found.append(f"<{inner}>")
    found += MUSTACHE_SLOT.findall(text)
    # TODO inside a slot already reported, e.g. <TODO>
    found += PLACEHOLDER_WORD.findall(MUSTACHE_SLOT.sub("", ANGLE_SLOT.sub("", text)))
    return list(dict.fromkeys(found))


def check_placeholders(skill_dir: Path, body: str, reached: set[Path]) -> None:
    documents = [("SKILL.md", body)]
    for path in sorted(reached):
        rel = path.relative_to(skill_dir)
        if path.suffix == ".md" and rel.name != "SKILL.md" and rel.parts[0] not in {"examples", "assets", "tests", "evals"}:
            documents.append((rel.as_posix(), path.read_text(encoding="utf-8")))
    for name, text in documents:
        slots = placeholders(text)
        if slots:
            shown = ", ".join(slots[:5]) + (" …" if len(slots) > 5 else "")
            warn(f"{name}: unfilled placeholders: {shown}")


def link_destination(raw: str) -> str | None:
    """The destination of `[text](raw)`, or None when raw is not a link destination.

    CommonMark allows spaces only inside <…>; `[roster](its link)` is illustrative text.
    """
    raw = raw.strip()
    if raw.startswith("<"):
        return raw[1:raw.index(">")] if ">" in raw else None
    head, _, title = raw.partition(" ")
    if title.strip() and title.strip()[0] not in "\"'(":
        return None
    return head or None


def reference_definitions(prose: str) -> list[str]:
    """Destinations of `[id]: dest` lines whose id is used as [text][id], [id][] or [id].

    A line such as `[Note]: keep it short` or a footnote `[^1]: …` is not a link definition
    unless something refers to it.
    """
    body = REF_DEFINITION.sub("", prose)
    used = set()
    for text, ref, shortcut in REF_USE.findall(body):
        used.add((ref or text or shortcut).strip().lower())
    return [dest for ref_id, dest in REF_DEFINITION.findall(prose) if ref_id.strip().lower() in used]


def file_targets(text: str, include_inline: bool = True) -> set[str]:
    """Markdown links (inline and reference-style) and standalone inline-code paths.

    Link syntax inside inline code is an example, not a link, so code spans are removed
    before links are read.
    """
    text = without_fenced_code(text)
    targets = set()
    for raw in re.findall(r"(?<!`)`([^`\n]+)`(?!`)", text) if include_inline else ():
        if re.fullmatch(r"[A-Za-z0-9_./-]+", raw) and "." in Path(raw).name:
            targets.add(raw)
    prose = INLINE_CODE.sub("", text)
    raws = re.findall(r"\]\(([^)\n]*)\)", prose) + reference_definitions(prose)
    for raw in raws:
        target = link_destination(raw)
        if not target:
            continue
        parsed = urlsplit(target)
        if not parsed.scheme and not parsed.netloc and parsed.path:
            targets.add(unquote(parsed.path))
    return {t for t in targets if not any(c in t for c in "<>*{}$") and not t.endswith("/")}


def exact_case(root: Path, path: Path) -> str | None:
    """The on-disk spelling when it differs from path only in letter case, else None.

    macOS and Windows find `Guide.md` for `guide.md`; Linux and zip readers do not.
    """
    current, actual, differs = root, [], False
    for part in path.relative_to(root).parts:
        names = os.listdir(current)
        if part not in names:
            match = next((n for n in names if n.lower() == part.lower()), None)
            if match is None:
                return None
            part, differs = match, True
        actual.append(part)
        current = current / part
    return "/".join(actual) if differs else None


def resolve_target(skill_dir: Path, origin: Path, target: str) -> Path:
    # Documentation uses both paths from the current file and skill-root paths.
    local = (origin.parent / target).resolve()
    rooted = (skill_dir / target).resolve()
    if target.startswith(("./", "../")) or local.exists():
        return local
    return rooted if rooted.exists() else local


def resource_graph(skill_dir: Path, skill_text: str):
    root = skill_dir.resolve()
    start = root / "SKILL.md"
    reached = {start}
    edges = {}
    frontier = [(start, skill_text)]
    while frontier:
        origin, text = frontier.pop()
        edges[origin] = set()
        explicit_links = file_targets(text, include_inline=False)
        for target in sorted(file_targets(text)):
            path = resolve_target(root, origin, target)
            if not path.is_relative_to(root):
                warn(f"{origin.relative_to(root)}: reference outside the skill: {target}")
                continue
            if not path.exists():
                if target in explicit_links:
                    err(f"{origin.relative_to(root)}: broken internal link: {target}")
                continue
            if not path.is_file():
                continue
            spelled = exact_case(root, path)
            if spelled:
                message = (f"{origin.relative_to(root)}: {target} differs in letter case from the file "
                           f"{spelled}; it breaks on case-sensitive file systems")
                if target in explicit_links:
                    err(message)
                else:
                    warn(message)
                path = root / spelled
            edges[origin].add(path)
            if path not in reached:
                reached.add(path)
                if path.suffix == ".md" and path.relative_to(root).parts[0] not in {"examples", "assets", "tests", "evals"}:
                    try:
                        frontier.append((path, path.read_text(encoding="utf-8")))
                    except (UnicodeError, OSError) as exc:
                        err(f"Cannot read {path}: {exc}")
    return reached, edges


def check_resources(skill_dir: Path, skill_text: str) -> set[Path]:
    reached, edges = resource_graph(skill_dir, skill_text)
    direct = edges.get(skill_dir / "SKILL.md", set())
    for origin in direct:
        for nested in edges.get(origin, set()):
            if nested.suffix == ".md" and nested not in direct:
                warn(f"indirect reference: {nested.relative_to(skill_dir)}; consider linking it from SKILL.md")
    # Only documentation is checked for orphans. Code imports and copied asset
    # dependencies need runtime tests, not basename/string-containment guesses.
    for path in sorted(skill_dir.rglob("*.md")):
        rel = path.relative_to(skill_dir)
        if any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
            continue
        if path not in reached and path.name not in HUMAN_FILES and rel.parts[0] not in {"assets", "examples", "tests", "evals"}:
            warn(f"unreferenced document: {rel}")
    return reached


def check_sizes(skill_dir: Path, body: str) -> None:
    lines = len(body.splitlines())
    tokens = est_tokens(body)
    info(f"SKILL.md body: {lines} lines, ~{tokens} tokens")
    if lines > MAX_BODY_LINES:
        warn(f"SKILL.md body is {lines} lines, over the {MAX_BODY_LINES} threshold")
    if tokens > MAX_BODY_TOKENS:
        warn(f"SKILL.md body is ~{tokens} tokens, over the {MAX_BODY_TOKENS} threshold")

    refs = skill_dir / "references"
    docs = sorted(refs.rglob("*.md")) if refs.is_dir() else []
    # S3 flat reference documents count as references too
    docs += sorted(f for f in skill_dir.glob("*.md")
                   if FLAT_DOC.fullmatch(f.name) and f.name != "SKILL.md"
                   and f.name not in HUMAN_FILES and not f.name.startswith("LICENSE"))
    total = 0
    for f in docs:
        text = f.read_text(encoding="utf-8")
        t = est_tokens(text)
        total += t
        rel = f.relative_to(skill_dir).as_posix()
        info(f"{rel}: {len(text.splitlines())} lines, ~{t} tokens")
        if t > REF_ERROR_TOKENS:
            err(f"{rel}: ~{t} tokens, over the {REF_ERROR_TOKENS} error level")
        elif t > REF_WARN_TOKENS:
            warn(f"{rel}: ~{t} tokens, over the {REF_WARN_TOKENS} warning threshold")
        if len(text.splitlines()) > TOC_MIN_LINES and not TOC_HEADING.search(text):
            warn(f"{rel}: over {TOC_MIN_LINES} lines but has no table of contents")
    if total > REFS_TOTAL_ERROR:
        err(f"references total ~{total} tokens, over the {REFS_TOTAL_ERROR} error level")
    elif total > REFS_TOTAL_WARN:
        warn(f"references total ~{total} tokens, over the {REFS_TOTAL_WARN} warning threshold")


def main(argv: list[str]) -> int:
    errors.clear()
    warnings.clear()
    infos.clear()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_dir")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--allow-dirs", default="")
    parser.add_argument("--ignore-names", default="",
                        help="comma-separated globs (relative paths) exempt from the S7 file-name check")
    parser.add_argument("--profile", choices=("portable", "claude-code"), default="portable")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 3
    strict = args.strict
    allow_dirs = {d.strip() for d in args.allow_dirs.split(",") if d.strip()}
    ignore_names = [g.strip() for g in args.ignore_names.split(",") if g.strip()]
    skill_dir = Path(args.skill_dir).resolve()
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        print(f"Not found: {skill_md}")
        return 3

    text = skill_md.read_text(encoding="utf-8")
    fields, body = split_frontmatter(text)

    check_frontmatter(fields, skill_dir, args.profile)
    check_structure(skill_dir, allow_dirs)
    check_file_names(skill_dir, ignore_names)
    reached = check_resources(skill_dir, text)
    check_placeholders(skill_dir, body, reached)
    check_sizes(skill_dir, body)
    for f in sorted(skill_dir.rglob("*.md")):
        check_fences(f.relative_to(skill_dir), f.read_text(encoding="utf-8"))

    print(f"Checking skill: {skill_dir.name}/\n")
    for line in infos:
        print(f"  ·  {line}")
    if infos and (warnings or errors):
        print()
    for line in warnings:
        print(f"  !  {line}")
    for line in errors:
        print(f"  X  {line}")

    print(f"\nResult: {len(errors)} errors, {len(warnings)} warnings")
    if errors:
        return 1
    if warnings:
        return 1 if strict else 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, UnicodeError) as exc:
        print(f"Cannot read skill: {exc}", file=sys.stderr)
        sys.exit(3)
