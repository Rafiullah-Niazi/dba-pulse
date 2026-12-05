"""AI summary for DBA-Pulse (Gemini API) in English, Pashto and Dari, with a fallback text.

summarize() always returns a dict:
    {"summary": str, "source": "gemini" or "fallback", "error": str or None}
so the report can still be built when the AI call fails (no key, no internet, quota, wrong model name).
"""
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

try:                                   # imported as src.ai_summary (tests)
    from src import i18n
except ImportError:                    # started as a script: python src/ai_summary.py
    import i18n

ROOT = Path(__file__).resolve().parent.parent
ANALYSIS_PATH = ROOT / "data" / "analysis.json"
SUMMARY_PATH = ROOT / "data" / "summary.json"
MAX_FINDINGS = 20          # keep the prompt short
MAX_SUMMARY_CHARS = 1200   # keep the report tidy
LANGUAGE_NAMES = {
    "en": "English",
    "ps": "Pashto, written in the Pashto Arabic script",
    "fa": "Dari Persian as used in Afghanistan, written in the Persian Arabic script",
}

load_dotenv(ROOT / ".env")  # reads GEMINI_API_KEY and GEMINI_MODEL if the file exists


def build_prompt(analysis, lang="en"):
    """Build the text sent to the model: only the status and the findings."""
    findings = analysis.get("findings", [])[:MAX_FINDINGS]
    lines = [f"- [{f.get('severity', 'UNKNOWN')}] {f.get('area') or 'General'}: {f.get('message', '')}"
             for f in findings]
    return ("You are an assistant for a database administrator. Write a short plain-language summary "
            "(maximum 5 sentences) of this database health check for a non-technical manager. "
            "State the overall status, the most important problems and one recommended next step. "
            "Use only the data below and do not invent facts. "
            f"Write the answer in {LANGUAGE_NAMES.get(lang, LANGUAGE_NAMES['en'])}. "
            "Keep numbers, dates and technical names (such as USERS_DATA) exactly as they are.\n\n"
            f"Overall status: {analysis.get('overall_status', 'UNKNOWN')}\n"
            "Findings:\n" + ("\n".join(lines) or "- none"))


def fallback_summary(analysis, lang="en"):
    """Simple summary written by code, used when the AI call is not possible."""
    return i18n.fallback_summary(analysis, lang)


def _call_gemini(prompt, api_key, model):
    """Call the Gemini API. Imported here so this module loads even if the package is missing."""
    from google import genai
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(model=model, contents=prompt)
    return (response.text or "").strip()


def summarize(analysis, lang="en"):
    """Return the AI summary in one language, or the fallback text if anything goes wrong."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip()
    if not api_key or not model:
        return {"summary": fallback_summary(analysis, lang), "source": "fallback",
                "error": "GEMINI_API_KEY or GEMINI_MODEL is not set"}
    try:
        text = _call_gemini(build_prompt(analysis, lang), api_key, model)
        if not text:
            raise ValueError("empty response")
        return {"summary": text[:MAX_SUMMARY_CHARS], "source": "gemini", "error": None}
    except Exception as exc:  # any failure must not stop the report
        reason = f"{type(exc).__name__}: {exc}".replace(api_key, "***")[:300]
        return {"summary": fallback_summary(analysis, lang), "source": "fallback", "error": reason}


def summarize_all(analysis, langs=None):
    """Summaries in several languages. The top level keeps the English result for older readers."""
    langs = [l for l in (langs or i18n.LANGS) if l in i18n.LANGS] or ["en"]
    summaries = {lang: summarize(analysis, lang) for lang in langs}
    first = summaries.get("en") or summaries[langs[0]]
    return {"analyzed_at": analysis.get("analyzed_at"), "summary": first["summary"],
            "source": first["source"], "error": first["error"], "summaries": summaries}


def main():
    """Read data/analysis.json, write data/summary.json and print the results."""
    if hasattr(sys.stdout, "reconfigure"):          # Pashto and Dari text must not crash a redirected log file
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not ANALYSIS_PATH.exists():
        raise SystemExit("data/analysis.json not found. Run python main.py first.")
    analysis = json.loads(ANALYSIS_PATH.read_text(encoding="utf-8"))
    langs = [x.strip() for x in os.getenv("DBA_PULSE_LANGS", "en,ps,fa").split(",") if x.strip()]
    result = summarize_all(analysis, langs)
    SUMMARY_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    for lang, item in result["summaries"].items():
        print(f"\n[{lang}] Source: {item['source']}")
        if item["error"]:
            print("Reason :", item["error"])
        print(item["summary"])


if __name__ == "__main__":
    main()
