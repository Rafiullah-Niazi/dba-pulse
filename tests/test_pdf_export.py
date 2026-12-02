import shutil
import tempfile
import unittest
from pathlib import Path

from src import charts, pdf_export

ANALYSIS = {
    "overall_status": "CRITICAL", "analyzed_at": "2026-12-01T10:00:00", "collected_at": "2026-12-01T09:59:59",
    "finding_counts": {"CRITICAL": 1, "HIGH": 1},
    "findings": [{"area": "Backups", "severity": "HIGH", "message": "1 backup(s) failed."},
                 {"area": "Backups", "severity": "CRITICAL", "message": "Last backup is 21 days old <b>!</b>"}],
}


class TestPdfExport(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_pdf_is_created(self):
        out = pdf_export.build_pdf(ANALYSIS, None, None, self.tmp / "r.pdf")
        data = out.read_bytes()
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertGreater(len(data), 1500)

    def test_pdf_with_summary_and_chart(self):
        csv_path = self.tmp / "t.csv"
        csv_path.write_text("date,name,total_gb,used_gb,pct_used\n2026-11-04,SYSTEM,10,4.5,45\n2026-11-05,SYSTEM,10,4.6,46\n", encoding="utf-8")
        chart = charts.draw_trend(charts.read_history(csv_path), self.tmp / "c.png")
        summary = {"summary": "Backups need attention.", "source": "gemini"}
        out = pdf_export.build_pdf(ANALYSIS, summary, chart, self.tmp / "r.pdf")
        self.assertTrue(out.read_bytes().startswith(b"%PDF"))

    def test_pdf_without_findings(self):
        out = pdf_export.build_pdf(dict(ANALYSIS, findings=[], finding_counts={}), None, None, self.tmp / "r.pdf")
        self.assertTrue(out.exists())


if __name__ == "__main__":
    unittest.main()
