import json
import os
import shutil
import tempfile
import unittest

from src import report_generator

ANALYSIS = {"overall_status": "HIGH", "analyzed_at": "2026-12-01T10:00:00", "collected_at": "2026-12-01T09:59:59",
            "finding_counts": {"HIGH": 1},
            "findings": [{"area": "Backups", "severity": "HIGH", "message": "1 backup(s) failed."}]}


class TestReportLanguages(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, name, data):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return path

    def _build(self, summary=None, lang=None):
        analysis = self._write("analysis.json", ANALYSIS)
        summary_path = self._write("summary.json", summary) if summary else os.path.join(self.tmp, "none.json")
        out = os.path.join(self.tmp, "report.html")
        report_generator.generate_report(analysis, out, summary_path, os.path.join(self.tmp, "none.png"), lang)
        with open(out, encoding="utf-8") as f:
            return f.read()

    def test_all_three_languages_are_in_the_page(self):
        html = self._build()
        for lang in ("en", "ps", "fa"):
            self.assertIn(f"data-l='{lang}'", html)
        self.assertIn("1 backup(s) failed.", html)
        self.assertIn("1 بکاپ ناکام شو.", html)
        self.assertIn("1 بکاپ ناکام شد.", html)

    def test_chosen_language_is_checked(self):
        self.assertIn("id='lang-ps' aria-label='پښتو' checked", self._build(lang="ps"))
        self.assertIn("id='lang-en' aria-label='English' checked", self._build())

    def test_right_to_left_rules_exist(self):
        html = self._build()
        self.assertIn("direction:rtl", html)
        self.assertIn("border-inline-start", html)

    def test_page_needs_no_javascript(self):
        self.assertNotIn("<script", self._build())

    def test_summary_file_with_three_languages(self):
        summary = {"analyzed_at": ANALYSIS["analyzed_at"], "summary": "English text", "source": "gemini",
                   "summaries": {"en": {"summary": "English text", "source": "gemini"},
                                 "ps": {"summary": "پښتو متن", "source": "gemini"},
                                 "fa": {"summary": "متن دری", "source": "fallback"}}}
        html = self._build(summary)
        for text in ("English text", "پښتو متن", "متن دری"):
            self.assertIn(text, html)

    def test_missing_language_gets_automatic_summary(self):
        summary = {"analyzed_at": ANALYSIS["analyzed_at"], "summary": "Only English", "source": "gemini"}
        html = self._build(summary)
        self.assertIn("Only English", html)
        self.assertIn("عمومي حالت", html)      # Pashto automatic text


if __name__ == "__main__":
    unittest.main()
