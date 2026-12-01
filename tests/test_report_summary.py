import json
import os
import shutil
import tempfile
import unittest

from src import report_generator

ANALYSIS = {
    "overall_status": "HIGH",
    "analyzed_at": "2026-12-01T10:00:00",
    "finding_counts": {"HIGH": 1},
    "findings": [{"area": "Backups", "severity": "HIGH", "message": "1 backup(s) failed."}],
}


class TestReportSummary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, name, data):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return path

    def _build(self, summary):
        analysis_path = self._write("analysis.json", ANALYSIS)
        summary_path = self._write("summary.json", summary) if summary else os.path.join(self.tmp, "none.json")
        out = os.path.join(self.tmp, "report.html")
        report_generator.generate_report(analysis_path, out, summary_path)
        with open(out, encoding="utf-8") as f:
            return f.read()

    def test_summary_is_shown(self):
        html = self._build({"summary": "Backups need attention.", "source": "gemini",
                            "analyzed_at": ANALYSIS["analyzed_at"]})
        self.assertIn("Backups need attention.", html)
        self.assertIn("AI summary", html)

    def test_old_summary_is_ignored(self):
        html = self._build({"summary": "Old text.", "source": "gemini", "analyzed_at": "2020-01-01T00:00:00"})
        self.assertNotIn("Old text.", html)

    def test_summary_is_escaped(self):
        html = self._build({"summary": "<script>alert(1)</script>", "source": "fallback",
                            "analyzed_at": ANALYSIS["analyzed_at"]})
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)

    def test_report_without_summary_file(self):
        html = self._build(None)
        self.assertIn("DBA-Pulse Daily Health Report", html)
        self.assertNotIn("class='summary'", html)


if __name__ == "__main__":
    unittest.main()




    