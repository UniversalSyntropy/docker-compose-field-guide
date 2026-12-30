"""Tests for guide_index and the fieldguide CLI. Run: python -m unittest (from mcp-server/)."""

import contextlib
import io
import re
import unittest
from pathlib import Path

import fieldguide
import guide_index
from guide_index import GuideError, approx_tokens, section, toc

REPO = Path(__file__).resolve().parent.parent
BP = (REPO / "docs" / "BEST-PRACTICES.md").read_text(encoding="utf-8")


class Toc(unittest.TestCase):
    def test_lists_chapters_and_subsections_with_sizes(self):
        out = toc("best-practices")
        self.assertIn("3. Security hardening", out)
        self.assertIn("  3.2 Capability management", out)
        self.assertRegex(out, r"3\.2 Capability management  \(~\d+ tokens\)")

    def test_depth_2_hides_subsections(self):
        self.assertNotIn("3.2 Capability management", toc("best-practices", depth=2))

    def test_doc_name_forms(self):
        self.assertEqual(toc("BEST-PRACTICES.md"), toc("best-practices"))

    def test_toc_is_far_smaller_than_the_guide(self):
        self.assertLess(approx_tokens(toc("best-practices")), approx_tokens(BP) // 5)


class Section(unittest.TestCase):
    def test_by_number(self):
        text = section("best-practices", "3.2")
        self.assertTrue(text.startswith("### 3.2 Capability management"))
        self.assertNotIn("### 3.3", text)
        self.assertIn("cap_drop", text)

    def test_number_does_not_match_a_longer_number(self):
        # "3.2" must not return 13.2; "3" must return chapter 3, not 13
        self.assertTrue(section("best-practices", "3").startswith("## 3. Security hardening"))

    def test_chapter_includes_its_subsections(self):
        text = section("best-practices", "3")
        self.assertIn("### 3.2", text)
        self.assertNotIn("## 4. ", text)

    def test_by_title_text(self):
        self.assertTrue(section("best-practices", "capability management").startswith("### 3.2"))

    def test_section_is_far_smaller_than_the_guide(self):
        self.assertLess(len(section("best-practices", "3.2")), len(BP) // 10)

    def test_ambiguous_lists_candidates(self):
        with self.assertRaises(GuideError) as caught:
            section("best-practices", "volume")
        self.assertIn("matches", str(caught.exception))

    def test_not_found(self):
        with self.assertRaises(GuideError):
            section("best-practices", "no such heading here")
        with self.assertRaises(GuideError):
            section("best-practices", "  ")

    def test_hash_lines_in_code_fences_are_not_headings(self):
        import tempfile

        text = "# Doc\n\n## Real\n\n```bash\n# not a heading\n## also not\n```\n\n## Second\n\ntext\n"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "doc.md"
            path.write_text(text, encoding="utf-8")
            _, sections = guide_index._sections(path)
        self.assertEqual([title for _, title, _, _ in sections], ["Doc", "Real", "Second"])


class Documents(unittest.TestCase):
    def test_unknown_or_outside_doc_is_refused(self):
        for name in ("nope", "../README", "/etc/passwd", "reviews/2026-06-11-full-review", ""):
            with self.assertRaises(GuideError, msg=name):
                toc(name)

    def test_doc_names(self):
        self.assertIn("best-practices", guide_index.doc_names())
        self.assertIn("troubleshooting", guide_index.doc_names())


class Search(unittest.TestCase):
    def test_finds_sections_across_guides(self):
        out = guide_index.search("no-new-privileges", limit=50)
        self.assertIn("best-practices §", out)
        self.assertIn("troubleshooting §", out)

    def test_no_hit_and_short_term(self):
        self.assertIn("no section mentions", guide_index.search("zzzqqqxxy"))
        with self.assertRaises(GuideError):
            guide_index.search("a")


class Recipes(unittest.TestCase):
    def test_names_and_read(self):
        names = guide_index.recipe_names()
        self.assertIn("pihole", names)
        self.assertIn("services:", guide_index.read_recipe("pihole"))
        self.assertEqual(guide_index.read_recipe("pihole.yml"), guide_index.read_recipe("pihole"))

    def test_outside_paths_are_refused(self):
        for name in ("../monitoring", "..", "", "/etc", "nope", "pihole/docker-compose.yml"):
            with self.assertRaises(GuideError, msg=name):
                guide_index.read_recipe(name)


class Cli(unittest.TestCase):
    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = fieldguide.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_section(self):
        code, out, _ = self.run_cli("section", "best-practices", "3.2")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("### 3.2"))

    def test_error_goes_to_stderr_with_exit_1(self):
        code, out, err = self.run_cli("section", "best-practices", "no such heading")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("no heading matches", err)

    def test_recipes_and_lint(self):
        code, out, _ = self.run_cli("recipes")
        self.assertEqual(code, 0)
        self.assertIn("traefik", out.split())
        code, out, _ = self.run_cli("lint", str(REPO / "recipes" / "traefik" / "docker-compose.yml"))
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("No issues found"))


class ToolCount(unittest.TestCase):
    """The docs state how many MCP tools exist; keep that number true."""

    def test_stated_tool_count_matches_the_server(self):
        count = (REPO / "mcp-server" / "server.py").read_text(encoding="utf-8").count("@mcp.tool()")
        for rel in ("README.md", "docs/AGENT-SETUP.md", "docs/INDEX.md", "GITHUB-METADATA.md"):
            text = (REPO / rel).read_text(encoding="utf-8")
            stated = set(re.findall(r"(\d+) tools", text))
            self.assertEqual(stated, {str(count)}, f"{rel} states {stated}, server has {count}")


if __name__ == "__main__":
    unittest.main()
