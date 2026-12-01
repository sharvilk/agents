"""Tests for check_library.py (offline). Run from the skill folder: python3 -m unittest discover -s scripts"""
import tempfile
import unittest
from pathlib import Path

import check_library
from check_library import (CATEGORY_FILES, DOI_RE, TITLE_RE, YEAR_RE, check_file, check_online, main, notice,
                           record_years, retracted, title_matches)

GOOD = """# Choice & defaults

### Default effect

- **Mechanism:** People keep whatever is pre-selected.
- **Use for:** forms, settings.
- **Honest use:** Default to what most would choose.
- **Misuse:** Pre-ticked paid extras.
- **Evidence:** A: far higher consent where the default is to consent.
- **Sources:**
  - Johnson, E. J., & Goldstein, D. (2003). Do defaults save lives? *Science*, 302(5649), 1338–1339.
    DOI: 10.1126/science.1091721

## Considered and cut

- Status quo bias: merged into the default effect.
"""


def write(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


class CheckFile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def problems(self, text):
        return check_file(write(self.dir, "choice.md", text))[0]

    def test_good_entry_passes(self):
        problems, grades, dois = check_file(write(self.dir, "choice.md", GOOD))
        self.assertEqual(problems, [])
        self.assertEqual((grades["A"], grades["entries"], len(dois)), (1, 1, 1))

    def test_missing_field(self):
        self.assertIn("choice.md: Default effect: missing field 'Misuse'",
                      self.problems(GOOD.replace("- **Misuse:** Pre-ticked paid extras.\n", "")))

    def test_empty_field(self):
        self.assertIn("choice.md: Default effect: empty field 'Honest use'",
                      self.problems(GOOD.replace("Default to what most would choose.", "")))

    def test_bad_grade(self):
        problems = self.problems(GOOD.replace("**Evidence:** A:", "**Evidence:** Strong:"))
        self.assertIn("choice.md: Default effect: Evidence must start with a grade A, B or C", problems)

    def test_source_without_doi_or_url(self):
        problems = self.problems(GOOD.replace("    DOI: 10.1126/science.1091721\n", ""))
        self.assertTrue(any("no DOI or URL" in p for p in problems), problems)

    def test_url_source_is_allowed(self):
        text = GOOD.replace("DOI: 10.1126/science.1091721", "URL: https://example.org/report")
        self.assertEqual(self.problems(text), [])

    def test_too_many_sources(self):
        extra = "  - Other, A. (2001). A title. *J*, 1. DOI: 10.1000/x\n"
        text = GOOD.replace("\n## Considered", extra * 3 + "\n## Considered")
        self.assertTrue(any("needs 1 to 3 sources" in p for p in self.problems(text)))

    def test_missing_cut_section(self):
        self.assertTrue(any("Considered and cut" in p for p in self.problems(GOOD.split("## Considered")[0])))

    def test_duplicate_entry(self):
        entry = GOOD.split("## Considered")[0].split("\n", 2)[2]
        text = GOOD.replace("## Considered", entry + "## Considered")
        self.assertIn("choice.md: entry 'Default effect' appears twice", self.problems(text))

    def test_missing_file(self):
        self.assertEqual(check_file(self.dir / "nope.md")[0], ["nope.md: file missing"])


class ReviewFindings(unittest.TestCase):
    """Each test is a problem an adversarial review reproduced on 2026-11-25."""

    def test_an_entry_after_the_cut_section_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = GOOD + "\n### Hidden entry\n\n- **Mechanism:** x\n"
            problems = check_file(write(Path(tmp), "choice.md", text))[0]
        self.assertTrue(any("after '## Considered and cut'" in p for p in problems), problems)

    def test_withdrawals_and_concerns_are_caught(self):
        self.assertEqual(notice({"updated-by": [{"type": "withdrawal"}]}), "retracted")
        self.assertEqual(notice({"title": ["Retraction: a study"]}), "retracted")
        self.assertEqual(notice({"updated-by": [{"type": "expression_of_concern"}]}), "concern")
        self.assertIsNone(notice({"title": ["A clean paper"]}))

    def test_a_cited_subtitle_still_matches(self):
        self.assertTrue(title_matches("Nudge: Improving decisions about health, wealth, and happiness", "Nudge"))
        self.assertTrue(title_matches("*Nudge*", "Nudge"))

    def test_doi_forms(self):
        self.assertEqual(DOI_RE.search("x (DOI: 10.1000/abc)").group(1), "10.1000/abc")
        self.assertEqual(DOI_RE.search("x. doi: 10.1000/abc").group(1), "10.1000/abc")
        self.assertEqual(DOI_RE.search("x. DOI: https://doi.org/10.1000/abc").group(1), "10.1000/abc")

    def test_volume_and_issue_are_not_a_year(self):
        self.assertIsNone(YEAR_RE.search("Science, 302(5649), 1338"))
        self.assertEqual(YEAR_RE.search("Johnson (2003). Title.").group(1), "2003")

    def test_an_unreadable_title_fails_closed(self):
        original = check_library.crossref
        check_library.crossref = lambda doi: {"title": ["Do defaults save lives?"], "issued": {"date-parts": [[2003]]}}
        try:
            problems = check_online([("choice.md", "Default effect", "Johnson (2003) DOI: 10.1126/science.1091721")])
        finally:
            check_library.crossref = original
        self.assertTrue(any("cannot read the cited title" in p for p in problems), problems)

    def test_the_same_entry_in_two_files_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in CATEGORY_FILES:
                write(folder, name, GOOD.replace("Default effect", "Entry " + name))
            write(folder, "price.md", GOOD)
            write(folder, "framing.md", GOOD)
            self.assertEqual(main(["--library", str(folder)]), 1)


class Helpers(unittest.TestCase):
    def test_title_matching(self):
        self.assertTrue(title_matches("Do defaults save lives?", "Do Defaults Save Lives?"))
        self.assertFalse(title_matches("The limits of attraction", "Do Defaults Save Lives?"))

    def test_print_and_online_years_both_count(self):
        record = {"issued": {"date-parts": [[2017, 3]]}, "published-print": {"date-parts": [[2019, 1]]},
                  "published-online": {"date-parts": [[2017, 3, 2]]}}
        self.assertEqual(record_years(record), {2017, 2019})
        self.assertEqual(record_years({}), set())

    def test_retraction_is_detected(self):
        self.assertTrue(retracted({"title": ["x"], "updated-by": [{"type": "retraction"}]}))
        self.assertTrue(retracted({"title": ["RETRACTED: Procrastination, deadlines"]}))
        self.assertFalse(retracted({"title": ["Do defaults save lives?"], "updated-by": [{"type": "correction"}]}))

    def test_doi_pattern_takes_trailing_doi_only(self):
        self.assertEqual(DOI_RE.search("x. DOI: 10.1509/jmr.12.0061").group(1), "10.1509/jmr.12.0061")
        self.assertEqual(DOI_RE.search("x. DOI: 10.1509/jmr.12.0061.").group(1), "10.1509/jmr.12.0061")


class Main(unittest.TestCase):
    def test_whole_library_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in CATEGORY_FILES:
                write(folder, name, GOOD.replace("Default effect", "Entry " + name))
            self.assertEqual(main(["--library", str(folder)]), 0)
            write(folder, "price.md", "# Price\n")
            self.assertEqual(main(["--library", str(folder)]), 1)


if __name__ == "__main__":
    unittest.main()
