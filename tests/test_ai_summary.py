import os
import unittest
from unittest import mock

from src import ai_summary

ANALYSIS = {"overall_status": "HIGH", "findings": [
    {"area": "Backups", "severity": "HIGH", "message": "1 backup(s) failed."},
    {"area": "Tablespace", "severity": "MEDIUM", "message": "USERS_DATA is 91.0% full."}]}


class TestAiSummary(unittest.TestCase):
    def test_fallback_when_no_key(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "", "GEMINI_MODEL": ""}):
            result = ai_summary.summarize(ANALYSIS)
        self.assertEqual(result["source"], "fallback")
        self.assertIn("HIGH", result["summary"])

    def test_gemini_text_is_used(self):
        env = {"GEMINI_API_KEY": "key", "GEMINI_MODEL": "model"}
        with mock.patch.dict(os.environ, env), \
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
        many = {"overall_status": "HIGH", "findings": [
            {"area": "A", "severity": "LOW", "message": "m"}] * 30}
        prompt = ai_summary.build_prompt(many)
        self.assertEqual(prompt.count("- [LOW]"), ai_summary.MAX_FINDINGS)


if __name__ == "__main__":
    unittest.main()


    