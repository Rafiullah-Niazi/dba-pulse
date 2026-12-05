import os
import unittest
from unittest import mock

from src import ai_summary

ANALYSIS = {"overall_status": "HIGH", "analyzed_at": "2026-12-01T10:00:00", "findings": [
    {"area": "Backups", "severity": "HIGH", "message": "1 backup(s) failed."},
    {"area": "Tablespace", "severity": "MEDIUM", "message": "USERS_DATA is 91.0% full."}]}
ENV = {"GEMINI_API_KEY": "key", "GEMINI_MODEL": "model"}


class TestAiSummary(unittest.TestCase):
    def test_fallback_when_no_key(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""}):
            result = ai_summary.summarize(ANALYSIS)
        self.assertEqual(result["source"], "fallback")
        self.assertIn("HIGH", result["summary"])

    def test_gemini_text_is_used(self):
        with mock.patch.dict(os.environ, ENV), \
                mock.patch.object(ai_summary, "_call_gemini", return_value="All good."):
            result = ai_summary.summarize(ANALYSIS)
        self.assertEqual((result["source"], result["summary"]), ("gemini", "All good."))

    def test_fallback_when_call_fails_and_key_is_hidden(self):
        env = {"GEMINI_API_KEY": "secretkey", "GEMINI_MODEL": "model"}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(ai_summary, "_call_gemini", side_effect=RuntimeError("failed with secretkey")):
            result = ai_summary.summarize(ANALYSIS)
        self.assertEqual(result["source"], "fallback")
        self.assertNotIn("secretkey", result["error"])

    def test_fallback_text_without_findings(self):
        text = ai_summary.fallback_summary({"overall_status": "OK", "findings": []})
        self.assertIn("No findings", text)

    def test_prompt_limits_the_number_of_findings(self):
        many = {"overall_status": "HIGH", "findings": [{"area": "A", "severity": "LOW", "message": "m"}] * 30}
        self.assertEqual(ai_summary.build_prompt(many).count("- [LOW]"), ai_summary.MAX_FINDINGS)

    def test_prompt_asks_for_the_chosen_language(self):
        self.assertIn("Pashto", ai_summary.build_prompt(ANALYSIS, "ps"))
        self.assertIn("Dari", ai_summary.build_prompt(ANALYSIS, "fa"))
        self.assertIn("English", ai_summary.build_prompt(ANALYSIS, "en"))

    def test_fallback_is_written_in_the_chosen_language(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""}):
            ps = ai_summary.summarize(ANALYSIS, "ps")["summary"]
            fa = ai_summary.summarize(ANALYSIS, "fa")["summary"]
        self.assertIn("عمومي حالت", ps)
        self.assertIn("وضعیت عمومی", fa)

    def test_summarize_all_has_three_languages(self):
        with mock.patch.dict(os.environ, ENV), \
                mock.patch.object(ai_summary, "_call_gemini", side_effect=lambda p, k, m: "text for " + p[-1]):
            result = ai_summary.summarize_all(ANALYSIS)
        self.assertEqual(sorted(result["summaries"]), ["en", "fa", "ps"])
        self.assertEqual(result["analyzed_at"], ANALYSIS["analyzed_at"])
        self.assertEqual(result["summary"], result["summaries"]["en"]["summary"])


if __name__ == "__main__":
    unittest.main()
