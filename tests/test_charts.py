import shutil
import tempfile
import unittest
from pathlib import Path

from src import charts

CSV = """date,name,total_gb,used_gb,pct_used
2026-11-04,SYSTEM,10.0,4.5,45.0
2026-11-04,USERS_DATA,100.0,88.0,88.0
2026-11-05,SYSTEM,10.0,4.6,46.0
2026-11-05,USERS_DATA,100.0,89.0,89.0
2026-11-06,SYSTEM,10.0,4.7,47.0
2026-11-06,USERS_DATA,100.0,not-a-number,x
2026-11-06,USERS_DATA,100.0,90.0,90.0
"""


class TestCharts(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.csv = self.tmp / "tablespace.csv"
        self.csv.write_text(CSV, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_history_has_one_line_per_tablespace(self):
        history = charts.read_history(self.csv)
        self.assertEqual(sorted(history), ["SYSTEM", "USERS_DATA"])
        self.assertEqual(history["USERS_DATA"][-1], ("2026-11-06", 90.0))

    def test_only_last_days_are_used(self):
        history = charts.read_history(self.csv, days=2)
        self.assertEqual([d for d, _ in history["SYSTEM"]], ["2026-11-05", "2026-11-06"])

    def test_broken_rows_are_skipped(self):
        history = charts.read_history(self.csv)
        self.assertEqual(len(history["USERS_DATA"]), 3)

    def test_missing_file_gives_empty_history(self):
        self.assertEqual(charts.read_history(self.tmp / "none.csv"), {})

    def test_chart_file_is_created(self):
        out = charts.draw_trend(charts.read_history(self.csv), self.tmp / "trend.png")
        self.assertTrue(out.exists() and out.stat().st_size > 1000)

    def test_no_data_gives_no_chart(self):
        self.assertIsNone(charts.draw_trend({}, self.tmp / "x.png"))


if __name__ == "__main__":
    unittest.main()
