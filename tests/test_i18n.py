import unittest

from src import i18n

ANALYZER_MESSAGES = [
    "1 backup(s) failed.",
    "No successful backup found.",
    "Last successful backup is 21 days old (2026-11-10).",
    "Could not read backup date: 31/13/2026",
    "USERS_DATA is 91.0% full.",
    "Peak sessions reached 95.7% of the limit.",
    "7 blocked sessions recorded.",
    "1 blocked session(s) recorded.",
    "5 HIGH error(s) in the error log.",
]


class TestI18n(unittest.TestCase):
    def test_every_analyzer_message_is_translated(self):
        for message in ANALYZER_MESSAGES:
            for lang in ("ps", "fa"):
                local = i18n.localize_message(message, lang)
                self.assertNotEqual(local, message, f"{lang}: {message}")
                self.assertNotIn("{", local)                      # no placeholder left over

    def test_numbers_and_names_are_kept(self):
        self.assertIn("21", i18n.localize_message(ANALYZER_MESSAGES[2], "fa"))
        self.assertIn("2026-11-10", i18n.localize_message(ANALYZER_MESSAGES[2], "ps"))
        self.assertIn("USERS_DATA", i18n.localize_message(ANALYZER_MESSAGES[4], "ps"))
        self.assertIn("91.0", i18n.localize_message(ANALYZER_MESSAGES[4], "fa"))

    def test_severity_inside_message_is_translated(self):
        self.assertIn(i18n.SEVERITY["HIGH"]["fa"], i18n.localize_message(ANALYZER_MESSAGES[8], "fa"))

    def test_english_and_unknown_text_are_unchanged(self):
        self.assertEqual(i18n.localize_message(ANALYZER_MESSAGES[0], "en"), ANALYZER_MESSAGES[0])
        self.assertEqual(i18n.localize_message("typed by a person", "ps"), "typed by a person")
        self.assertEqual(i18n.localize_message(ANALYZER_MESSAGES[0], "xx"), ANALYZER_MESSAGES[0])

    def test_labels(self):
        self.assertEqual(i18n.severity_label("CRITICAL", "ps"), "بحراني")
        self.assertEqual(i18n.severity_label("SOMETHING", "fa"), "SOMETHING")
        self.assertEqual(i18n.area_label("Backups", "fa"), "بکاپ‌ها")

    def test_all_report_texts_exist_in_every_language(self):
        for key, texts in i18n.REPORT.items():
            for lang in i18n.LANGS:
                self.assertTrue(texts.get(lang), f"{key} is missing in {lang}")

    def test_fallback_summary_in_each_language(self):
        analysis = {"overall_status": "HIGH", "findings": [
            {"severity": "HIGH", "message": "1 backup(s) failed."}, {"severity": "LOW", "message": "x"}]}
        self.assertTrue(i18n.fallback_summary(analysis, "en").startswith("Overall status: HIGH. 2 finding(s): 1 HIGH, 1 LOW."))
        for lang in ("ps", "fa"):
            text = i18n.fallback_summary(analysis, lang)
            self.assertIn(i18n.SEVERITY["HIGH"][lang], text)
        self.assertIn("No findings", i18n.fallback_summary({"overall_status": "OK", "findings": []}, "en"))


if __name__ == "__main__":
    unittest.main()
