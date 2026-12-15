"""Behavioral regression tests; all generated skills live in temporary folders."""
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

# the skill lives in skills/; its tests live in dev/ so they are not installed with it
ROOT = Path(__file__).resolve().parents[3] / "skills/best-practice-skill-create"
spec = importlib.util.spec_from_file_location("checker", ROOT / "scripts/check_skill.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

# skill-creator's quick_validate is the gate of package_skill.py; the portable profile must agree with it
SKILL_CREATOR = Path(os.environ.get(
    "SKILL_CREATOR_DIR",
    Path.home() / ".claude/plugins/marketplaces/claude-plugins-official/plugins/skill-creator/skills/skill-creator"))


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.skill = Path(self.temp.name) / "demo"
        self.skill.mkdir()

    def write(self, text, name="SKILL.md"):
        path = self.skill / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_check(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return checker.main([str(self.skill), *args])

    def header(self, name="demo", description="Valid description"):
        return f"---\nname: {name}\ndescription: {description}\n---\n"

    def test_folded_and_literal_description_limits(self):
        for style in (">", "|"):
            for count, expected in ((20, 0), (1100, 1)):
                with self.subTest(style=style, count=count):
                    self.write(self.header(description=style + "\n  " + "x" * count))
                    self.assertEqual(expected, self.run_check())

    def test_empty_and_non_string_description(self):
        for value in (">", "|", "null", "123", "[]", "true", '\'   \''):
            with self.subTest(value=value):
                self.write(self.header(description=value))
                self.assertEqual(1, self.run_check())

    def test_quoted_name_and_yaml_separator_in_value(self):
        self.write(self.header(name='"demo"', description='"a --- b"'))
        self.assertEqual(0, self.run_check())

    def test_invalid_names_even_when_directory_matches(self):
        for name in ("-demo", "demo-", "demo--bad", "a" * 65):
            checker.errors.clear()
            checker.check_frontmatter({"name": name, "description": "OK"}, Path(name))
            self.assertTrue(checker.errors, name)

    def test_invalid_yaml_and_duplicate_keys(self):
        for text in ("---\nname: [\n---\n", "---\n- demo\n---\n",
                     "---\nname: demo\nname: other\ndescription: OK\n---\n",
                     "---\nname: demo\ndescription: OK\nmetadata:\n  x: one\n  x: two\n---\n"):
            self.write(text)
            self.assertEqual(1, self.run_check())

    def test_missing_name_is_error(self):
        self.write("---\ndescription: OK\n---\n")
        self.assertEqual(1, self.run_check())

    def test_portable_metadata_and_extensions(self):
        self.write("---\nname: demo\ndescription: OK\nmetadata:\n  keywords: [one, two]\n---\n")
        self.assertEqual(1, self.run_check())
        self.write("---\nname: demo\ndescription: OK\ncontext: fork\n---\n")
        self.assertEqual(1, self.run_check())
        self.assertEqual(0, self.run_check("--profile", "claude-code"))

    def test_folded_keyword_stuffing(self):
        self.write(self.header(description='>\n  "a" "b" "c" "d" "e"'))
        self.assertEqual(2, self.run_check())
        self.assertEqual(1, self.run_check("--strict"))

    def test_fences_match_kind_and_length(self):
        for body, expected in (("~~~python\nx=1\n", 1),
                               ("```python\nx=1\n~~~\n", 1),
                               ("````markdown\n```python\nx=1\n```\n````\n", 0),
                               ("~~~python\nx=1\n~~~\n", 0)):
            with self.subTest(body=body):
                self.write(self.header() + body)
                self.assertEqual(expected, self.run_check())

    def test_links_with_anchors_and_spaces(self):
        self.write(self.header() + "[Guide](references/my%20guide.md#section)\n")
        self.assertEqual(1, self.run_check())
        self.write("# Section\n", "references/my guide.md")
        self.assertEqual(2, self.run_check())  # link resolves; only the S7 name warning remains

    def test_file_names_follow_extension_style(self):
        for name, expected in (("scripts/check_skill.py", 0), ("scripts/check-skill.py", 2),
                               ("scripts/run-tests.sh", 0), ("scripts/run_tests.sh", 2),
                               ("scripts/ReportBuilder.java", 0), ("scripts/report_builder.java", 2),
                               ("scripts/Get-Report.ps1", 0), ("assets/evals.json.template", 0),
                               ("assets/SKILL.md.template", 0), ("LICENSE.txt", 0),
                               ("scripts/__init__.py", 0), ("references/MyGuide.md", 2),
                               ("scripts/_helpers.py", 0), ("scripts/Cargo.toml", 0),
                               ("scripts/CMakeLists.txt", 0), ("assets/fonts/Inter-Bold.ttf", 0),
                               ("assets/docx/commentsExtended.xml", 0)):
            with self.subTest(name=name):
                for f in self.skill.rglob("*"):
                    if f.is_file() and f.name != "SKILL.md":
                        f.unlink()
                self.write(self.header())
                self.write("x", name)
                self.assertEqual(expected, self.run_check())

    def test_ignore_names_exempts_fixed_names(self):
        self.write(self.header())
        self.write("-- init", "scripts/migrations/001_init.sql")
        self.assertEqual(2, self.run_check())
        self.assertEqual(0, self.run_check("--ignore-names=scripts/migrations/*.sql"))

    def test_relative_nested_reference_and_broken_link(self):
        self.write(self.header() + "`references/guide.md`\n")
        self.write("[Details](details.md)\n", "references/guide.md")
        self.write("# Details\n", "references/details.md")
        self.assertEqual(2, self.run_check())
        self.write(self.header() + "`references/guide.md` `references/details.md`\n")
        self.assertEqual(0, self.run_check())
        self.write("[Missing](missing.md)\n", "references/guide.md")
        self.assertEqual(1, self.run_check())

    def test_deep_nesting_only_applies_to_references(self):
        self.write(self.header() + "Read `references/guide.md`.\n")
        self.write("# Guide\n", "references/guide.md")
        self.write("x", "assets/eval-case/graders/01-expected-output.md")
        self.write("x = 1\n", "scripts/pkg/core/util.py")
        self.assertEqual(0, self.run_check())
        self.write("# Deep\n", "references/a/b/deep.md")
        self.assertEqual(2, self.run_check())
        self.assertTrue(any("deep nesting" in w for w in checker.warnings))

    def test_duplicate_basename_does_not_hide_orphan(self):
        self.write(self.header() + "`references/guide.md`\n")
        self.write("# Guide\n", "references/guide.md")
        self.write("# Other\n", "other/guide.md")
        self.assertEqual(2, self.run_check("--allow-dirs=other"))

    def test_missing_parent_relative_link_is_error(self):
        self.write(self.header() + "`references/guide.md`\n")
        self.write("[Missing](../missing.md)\n", "references/guide.md")
        self.assertEqual(1, self.run_check())

    def test_license_and_conventional_directories_are_allowed(self):
        self.write(self.header() + "`agents/reviewer.md`\n")
        self.write("License text", "LICENSE.txt")
        self.write("{}", "evals/evals.json")
        self.write("# Reviewer", "agents/reviewer.md")
        self.write("[Illustration](not-a-real-file.md)", "examples/sample.md")
        self.assertEqual(0, self.run_check("--strict"))

    def test_fenced_example_link_is_not_a_dependency(self):
        self.write(self.header() + "```markdown\n[Example](missing.md)\n```\n")
        self.assertEqual(0, self.run_check())

    def test_documented_wrong_description_is_keyword_stuffing(self):
        # The "ALSO WRONG" example in references/frontmatter-full.md: commas between
        # quoted strings must not count as prose words.
        wrong = ('\'Evaluate ideas. "validate idea", "should I build this", "is this idea any good", '
                 '"compare ideas", "should I invest", "market analysis"\'')
        self.write(self.header(description=wrong))
        self.assertEqual(2, self.run_check())
        right = ('>\n  Evaluate whether an idea is worth trying, based on evidence and actual resources.\n'
                 '  Triggers: "validate idea", "should I build this", "compare these ideas", "x", "y".')
        self.write(self.header(description=right))
        self.assertEqual(0, self.run_check())

    def test_flat_uppercase_reference_is_allowed_and_measured(self):
        self.write(self.header() + "Read `REFERENCE.md` and `FORMS.md` when needed.\n")
        self.write("# Reference\n", "REFERENCE.md")
        self.write("# Forms\n", "FORMS.md")
        self.assertEqual(0, self.run_check("--strict"))
        self.write("# Reference\n" + "line\n" * 120, "REFERENCE.md")
        self.assertEqual(2, self.run_check())  # TOC warning, as for references/
        self.write("# Reference\n## Contents\n" + ("x" * 500 + "\n") * 100, "REFERENCE.md")
        self.assertEqual(2, self.run_check())  # ~12.5k tokens, over the warning threshold
        self.assertTrue(any("REFERENCE.md" in w and "tokens" in w for w in checker.warnings))

    def test_toc_heading_variants(self):
        self.write(self.header() + "Read `references/guide.md`.\n")
        for heading in ("## Contents", "## Table of contents", "### TOC"):
            with self.subTest(heading=heading):
                self.write("# Guide\n" + heading + "\n" + "line\n" * 120, "references/guide.md")
                self.assertEqual(0, self.run_check())

    def test_placeholders(self):
        for description, body, expected in (
            ("<TODO>", "", 1),
            ('>\n  <One sentence saying what the skill does.>\n  Triggers: "<phrase>".', "", 1),
            ("Valid description", "1. <Step 1 — imperative mood.>\n", 2),
            ("Valid description", "Finish this. TODO\n", 2),
            ("Valid description", "Run `check.py <skill-name>`.\n", 0),
            ("Valid description", "Open a tab with `claude -n <prefix>-<role>\n  --flag` and wait.\n", 0),
            ("Valid description", "```\n<skill-name>/\n```\n", 0),
            ("Valid description", "Wrap old patterns in <details> and <summary>.\n", 0),
            ("Valid description", "See <https://agentskills.io/specification>.\n", 0),
        ):
            with self.subTest(description=description, body=body):
                self.write(self.header(description=description) + body)
                self.assertEqual(expected, self.run_check())

    def test_angle_brackets_in_description_follow_the_upload_profile(self):
        # portable: any < or > fails, as in quick_validate; claude-code: only tag- or slot-like markup warns
        for description, portable, claude_code in (
            ("Formats <b>bold</b> release notes when asked for release notes.", 1, 2),
            ('"Formats meeting notes <!-- internal --> when asked to tidy notes."', 1, 0),
            ("Splits logs into chunks < 2 MB and warns about files > 10 GB when asked.", 1, 0),
            ("Splits log files that are > 10 MB into chunks < 2 MB when asked.", 1, 0),
            ("Compresses images <5 MB and skips files >20 MB when asked.", 1, 0),
            ('"Works on one problem. Usage: /solve <the problem, or a file holding it>"', 1, 2),
            ("Splits logs into chunks under 2 MB when asked.", 0, 0),
        ):
            with self.subTest(description=description):
                self.write(self.header(description=description))
                self.assertEqual(portable, self.run_check())
                self.assertEqual(claude_code, self.run_check("--profile", "claude-code"))

    @unittest.skipUnless((SKILL_CREATOR / "scripts/quick_validate.py").is_file(), "skill-creator not installed")
    def test_portable_description_rules_agree_with_quick_validate(self):
        for description in ("Splits logs into chunks < 2 MB when asked.", "Formats <b>bold</b> notes.",
                            "Splits logs into chunks under 2 MB when someone asks to split logs."):
            with self.subTest(description=description):
                self.write(self.header(description=description) + "Body\n")
                result = subprocess.run([sys.executable, "-m", "scripts.quick_validate", str(self.skill)],
                                        cwd=SKILL_CREATOR, capture_output=True, text=True,
                                        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
                self.assertEqual(result.returncode != 0, self.run_check() == 1, result.stdout)

    def test_todo_as_subject_is_not_a_placeholder(self):
        for description, expected in (
            ("Finds TODO and FIXME comments and turns them into tickets when asked to triage TODO markers.", 0),
            # certainly unfinished: errors
            ("TODO", 1), ('"TBD."', 1), ("[TODO]", 1),
            # ambiguous: warnings, which still fail --strict
            ('"TODO: say what the skill does."', 2), ("Builds the [TBD] report.", 2),
            ("TODO write the description later", 2), ("Builds the weekly report when asked. (TODO add triggers)", 2),
            ("Builds the weekly report when asked. TODO add triggers", 2),
            ("Lists code markers (TODO, FIXME, XXX) and turns them into tickets when asked.", 2),
            ("TODO comments are grouped by owner and turned into tickets when someone asks.", 2),
            ("Builds the {{team}} report.", 2),
            ("Renders Handlebars templates such as {{title}} when someone asks to fill a template.", 2),
            ("Explains workflow expressions like ${{ github.event.pull_request.title }} when asked.", 2),
        ):
            with self.subTest(description=description):
                self.write(self.header(description=description))
                self.assertEqual(expected, self.run_check())

    def test_scaffold_description_fails_on_both_profiles_and_usage_syntax_warns(self):
        template = ('>\n  <One sentence saying what the skill does.>\n  Triggers: "<a phrase>".\n'
                    '  <Not for: the near-misses.>')
        self.write(self.header(description=template))
        self.assertEqual(2, self.run_check("--profile", "claude-code"))  # hand-written slots: ambiguous
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(0, subprocess.run([sys.executable, str(ROOT / "scripts/scaffold_skill.py"), "demo"],
                                               cwd=directory, capture_output=True).returncode)
            for profile in ("portable", "claude-code"):
                with self.subTest(profile=profile), redirect_stdout(io.StringIO()):
                    self.assertEqual(1, checker.main([str(Path(directory) / "demo"), "--profile", profile]))
                    self.assertTrue(any("template placeholders" in e for e in checker.errors))
        for usage in ('"Works on one problem. Usage: /solve <the problem, or a file holding it>"',
                      '"Reviews one pull request. Usage: /review <PR number>"',
                      '\'Greets people by name. Usage: /greet "<name>" when someone asks for a greeting.\''):
            with self.subTest(usage=usage):
                self.write(self.header(description=usage))
                self.assertEqual(2, self.run_check("--profile", "claude-code"))

    def test_allowed_tools_list_is_claude_code_only(self):
        self.write("---\nname: demo\ndescription: OK\nallowed-tools:\n  - Read\n  - Bash(ls *)\n---\n")
        self.assertEqual(1, self.run_check())
        self.assertEqual(0, self.run_check("--profile", "claude-code"))
        for bad in ("[]", "[1, 2]", "''"):
            with self.subTest(bad=bad):
                self.write(f"---\nname: demo\ndescription: OK\nallowed-tools: {bad}\n---\n")
                self.assertEqual(1, self.run_check("--profile", "claude-code"))
        self.write("---\nname: demo\ndescription: OK\nallowed-tools: Read Bash(ls *)\n---\n")
        self.assertEqual(0, self.run_check())

    def test_link_syntax_that_is_not_a_link(self):
        for body in ("Write links as `[title](path/to/file.md)` so the checker follows them.\n",
                     'Say: "I added the row to [Team roster](its link)."\n',
                     "1. Prepare\n   - Run:\n\n     ```bash\n     cat [notes](missing.md)\n     ```\n\n2. Done\n"):
            with self.subTest(body=body):
                self.write(self.header() + body)
                self.assertEqual(0, self.run_check("--strict"))

    def test_bracketed_labels_and_footnotes_are_not_link_definitions(self):
        for body in ("[Note]: keep the report under one page.\n\n[Step 1]: Run the extractor.\n",
                     "The report is weekly[^1].\n\n[^1]: Agreed with the team in planning.\n"):
            with self.subTest(body=body):
                self.write(self.header() + body)
                self.assertEqual(0, self.run_check("--strict"))
        self.write(self.header() + "Read the [guide] first.\n\n[guide]: references/missing.md\n")
        self.assertEqual(1, self.run_check())  # shortcut reference to a missing file

    def test_reference_style_and_case_mismatched_links(self):
        self.write("# Guide\n", "references/guide.md")
        self.write(self.header() + "Read [the guide][g] first.\n\n[g]: references/guide.md\n")
        self.assertEqual(0, self.run_check("--strict"))
        self.write(self.header() + "Read [the guide][g] first.\n\n[g]: references/missing.md\n")
        self.assertEqual(1, self.run_check())
        self.write(self.header() + "Read [the guide](references/Guide.md) first.\n")
        self.assertEqual(1, self.run_check())
        self.assertTrue(any("letter case" in e for e in checker.errors))
        self.write(self.header() + "Read [the guide](<references/guide.md> \"Guide\") first.\n")
        self.assertEqual(0, self.run_check("--strict"))

    def test_unclosed_fence_inside_a_list_item_is_found(self):
        self.write(self.header() + "1. Run:\n\n     ```bash\n     echo hi\n")
        self.assertEqual(1, self.run_check())

    def test_keyword_list_counts_list_like_clauses_only(self):
        prose_enumeration = (
            ">\n  Internal standard for creating, reviewing, verifying and revising Agent Skills in the\n"
            "  plugin set — directory layout, frontmatter, writing style, validation thresholds, eval\n"
            "  standards and a read-only verification protocol. Use when creating a new skill, editing a\n"
            "  SKILL.md, reviewing or auditing a skill another person wrote, or deciding whether a process\n"
            "  should become a skill. Not for files that merely have YAML (blog posts, docker-compose, CI\n"
            "  workflows), or for using an existing skill.")
        for description, expected in (
            (prose_enumeration, 0),
            (">\n  Prepares a repository for agent CLIs (Claude Code, Codex, Cursor, Gemini, opencode and\n"
             "  others): scans the repo read-only, then writes AGENTS.md as the single agent guide, thin\n"
             "  CLAUDE.md or GEMINI.md files that import it, and orca.yaml.", 0),
            ("Handles pdf, docx, xlsx, pptx, csv, json, xml, html files.", 2),
            ("Handles pdf, docx, xlsx, pptx, csv, json, xml, html and many other office and data file formats.", 2),
            (">\n  Use this for document work. Tasks: extract, fill, merge, split, ocr, convert, watermark, rotate.", 2),
            # dumps behind a long head, with slashes, semicolons, spaces, full-width commas
            ("Handles documents of many different kinds such as pdf, docx, xlsx, pptx, csv, tsv, json, yaml, xml, html.", 2),
            ("Handles pdf/docx/xlsx/pptx/csv/tsv/json/yaml/xml/html/markdown/rtf/odt files.", 2),
            ("Handles pdf; docx; xlsx; pptx; csv; tsv; json; yaml; xml; html; markdown; rtf.", 2),
            ("pdf docx xlsx pptx csv tsv json yaml xml html markdown rtf odt epub mobi azw3 djvu", 2),
            ("处理文档，表格，幻灯片，图片，音频，视频，压缩包，代码，日志，配置，邮件，日历。", 2),
            # prose: several short enumerations (pptx style), Chinese and Vietnamese sentences
            ('"Use this skill any time a .pptx file is involved in any way — as input, output, or both. '
             'This includes: creating slide decks, pitch decks, or presentations; reading, parsing, or '
             'extracting text from any .pptx file; editing, modifying, or updating existing presentations; '
             'combining or splitting slide files; working with templates, layouts, speaker notes, or comments."', 0),
            ("根据已合并的拉取请求生成团队周报, 按史诗分组, 列出风险, 标注延期, 汇总指标, 附上链接, 说明下周计划, 最后给出结论。", 0),
            # prose in other languages, noun-heavy English and repository paths
            ("Membuat laporan mingguan tim berdasarkan pull request yang sudah digabung minggu ini beserta "
             "tiket Jira yang sudah ditutup. Gunakan ketika seseorang meminta laporan mingguan.", 0),
            ("Erstellt den Wochenbericht des Teams aus den zusammengefuehrten Pull Requests und den "
             "geschlossenen Tickets der laufenden Woche. Verwenden wenn jemand nach dem Wochenbericht fragt.", 0),
            ("Tao bao cao tuan cua nhom tu cac pull request da merge va ticket Jira da dong trong tuan. "
             "Dung khi ai do hoi bao cao tuan.", 0),
            ("Generates weekly sales report charts showing revenue growth across European retail stores "
             "during peak holiday trading periods. Use when someone asks for the sales deck.", 0),
            ("Keeps route handlers and their tests in step. Use when someone edits files under "
             "src/app/api/routes/v1/users or tests/app/api/routes/v1/users.", 0),
            (">-\n  Tạo báo cáo tuần của nhóm từ các pull request đã merge và ticket Jira đã đóng.\n"
             "  Dùng khi ai đó hỏi báo cáo tuần. Triggers: \"báo cáo tuần\", \"cập nhật thứ sáu\".", 0),
        ):
            with self.subTest(description=description[:30]):
                self.write(self.header(description=description))
                self.assertEqual(expected, self.run_check())

    def test_trigger_quotes_and_block_style_do_not_change_the_verdict(self):
        prose = ("Builds the weekly status report from merged pull requests. Use when someone asks for "
                 "the weekly report. Triggers: ")
        triggers = ["weekly report", "friday update", "what shipped", "status mail", "sprint recap",
                    "team digest", "release recap", "weekly summary"]
        for left, right in (('"', '"'), ("'", "'"), ("“", "”"), ("‘", "’")):
            with self.subTest(quote=left):
                listed = ", ".join(f"{left}{t}{right}" for t in triggers)
                self.write("---\nname: demo\ndescription: >-\n  " + prose + listed + ". Not for release notes.\n---\n")
                self.assertEqual(0, self.run_check())
        text = ("Internal standard for creating, reviewing and\n  revising Agent Skills. Use when someone creates,\n"
                "  edits or reviews a skill, audits one written by someone else, verifies it, or\n"
                "  asks whether a repeated process should become a skill.")
        for style in (">", "|"):
            with self.subTest(style=style):
                self.write(self.header(description=style + "\n  " + text))
                self.assertEqual(0, self.run_check())

    def test_more_placeholder_forms(self):
        for body in ("Builds the {{team}} report.\n", "todo: add the output format\n", "Replace XXX with the epic.\n"):
            with self.subTest(body=body):
                self.write(self.header() + body)
                self.assertEqual(2, self.run_check())

    def test_reserved_words_follow_the_upload_profile(self):
        self.skill = Path(self.temp.name) / "claude-helper"
        self.skill.mkdir()
        self.write(self.header(name="claude-helper"))
        self.assertEqual(1, self.run_check())                            # portable: rejected on upload
        self.assertEqual(2, self.run_check("--profile", "claude-code"))  # Claude Code: warning only

    def test_unknown_option_and_missing_path_are_usage_errors(self):
        self.write(self.header())
        self.assertEqual(3, self.run_check("--typo"))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(3, checker.main([str(self.skill / "missing")]))


class ScaffoldTests(unittest.TestCase):
    def run_scaffold(self, cwd, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/scaffold_skill.py"), *args],
                              cwd=cwd, capture_output=True, text=True)

    def test_spaced_and_equals_options_create_requested_resources(self):
        for equals in (False, True):
            with self.subTest(equals=equals), tempfile.TemporaryDirectory() as directory:
                base = Path(directory) / "output with spaces"
                options = ([f"--dir={base}", "--with=references,scripts"] if equals else
                           ["--dir", str(base), "--with", "references,scripts"])
                result = self.run_scaffold(directory, "demo", *options)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertTrue((base / "demo/references/guide.md").is_file())
                self.assertTrue((base / "demo/scripts/run.py").is_file())
                result = subprocess.run([sys.executable, str(base / "demo/scripts/run.py")], capture_output=True)
                self.assertEqual(0, result.returncode, result.stderr)

    def test_unknown_options_and_bad_names_make_no_files(self):
        with tempfile.TemporaryDirectory() as directory:
            for args in (("demo", "--typo"), ("demo--bad",), ("demo", "--with=oops")):
                self.assertEqual(3, self.run_scaffold(directory, *args).returncode)
                self.assertEqual([], list(Path(directory).iterdir()))

    def test_existing_skill_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(0, self.run_scaffold(directory, "demo").returncode)
            path = Path(directory) / "demo/SKILL.md"
            path.write_text("keep me")
            self.assertEqual(3, self.run_scaffold(directory, "demo").returncode)
            self.assertEqual("keep me", path.read_text())

    def test_yaml_scalar_names_remain_strings(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ("123", "true", "null", "on"):
                self.assertEqual(0, self.run_scaffold(directory, name).returncode)
                with redirect_stdout(io.StringIO()):
                    checker.main([str(Path(directory) / name)])
                self.assertFalse([e for e in checker.errors if "`name`" in e], name)

    def test_fresh_scaffold_is_not_clean_until_placeholders_are_filled(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(0, self.run_scaffold(directory, "demo").returncode)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(1, checker.main([str(Path(directory) / "demo")]))
            self.assertTrue(any("placeholders" in e for e in checker.errors))

    def test_evals_option_creates_a_loadable_case_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(0, self.run_scaffold(directory, "demo", "--with=evals").returncode)
            case = Path(directory) / "demo/evals/first-case"
            self.assertIn("[demo]", (case / "prompt.md").read_text())
            self.assertIn('schema_version: "1.1"', (case / "case.yaml").read_text())
            self.assertIn("name: first-case", (case / "case.yaml").read_text())
            self.assertTrue((case / "graders/01-expected-output.md").read_text().startswith("---\ntype: llm"))
            self.assertFalse((Path(directory) / "demo/evals/evals.json").exists())

    def test_skill_md_is_built_from_the_assets_template(self):
        template = (ROOT / "assets/SKILL.md.template").read_text()
        frame = template.split("\n## Related files\n")[0]
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(0, self.run_scaffold(directory, "demo-skill").returncode)
            plain = (Path(directory) / "demo-skill/SKILL.md").read_text()
            expected = frame.replace('"<skill-name>"', '"demo-skill"').replace("<Skill title>", "Demo skill")
            self.assertEqual(expected.rstrip("\n") + "\n", plain)  # no empty Related files section
            self.assertEqual(0, self.run_scaffold(directory, "with-refs", "--with=references").returncode)
            with_refs = (Path(directory) / "with-refs/SKILL.md").read_text()
            self.assertIn("## Related files\n\n- `references/guide.md`", with_refs)

    def test_next_steps_point_at_the_real_checker(self):
        with tempfile.TemporaryDirectory() as directory:
            output = self.run_scaffold(directory, "demo").stdout
            self.assertIn(str(ROOT / "scripts" / "check_skill.py"), output)


if __name__ == "__main__":
    unittest.main()
