"""AI summary for DBA-Pulse (Gemini API) with a fallback text.

summarize() always returns a dict:
    {"summary": str, "source": "gemini" or "fallback", "error": str or None}
so the report can still be built when the AI call fails (no key, no internet, quota, wrong model name).
"""
import json
import os
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
ANALYSIS_PATH = ROOT / "data" / "analysis.json"
SUMMARY_PATH = ROOT / "data" / "summary.json"
SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
MAX_FINDINGS = 20          # keep the prompt short
MAX_SUMMARY_CHARS = 1200   # keep the report tidy

load_dotenv(ROOT / ".env")  # reads GEMINI_API_KEY and GEMINI_MODEL if the file exists


def build_prompt(analysis):
    """Build the text sent to the model: only the status and the findings."""
    findings = analysis.get("findings", [])[:MAX_FINDINGS]
    lines = [f"- [{f.get('severity', 'UNKNOWN')}] {f.get('area') or 'General'}: {f.get('message', '')}"
             for f in findings]
    return ("You are an assistant for a database administrator. Write a short plain-English summary "
            "(maximum 5 sentences) of this database health check for a non-technical manager. "
            "State the overall status, the most important problems and one recommended next step. "
            "Use only the data below and do not invent facts.\n\n"
            f"Overall status: {analysis.get('overall_status', 'UNKNOWN')}\n"
            "Findings:\n" + ("\n".join(lines) or "- none"))


def fallback_summary(analysis):
    """Simple summary written by code, used when the AI call is not possible."""
    status = analysis.get("overall_status", "UNKNOWN")
    findings = analysis.get("findings", [])
    if not findings:
        return f"Overall status: {status}. No findings were reported, so no action is needed."
    counts = Counter(f.get("severity", "UNKNOWN") for f in findings)
    order = SEVERITY_ORDER + sorted(set(counts) - set(SEVERITY_ORDER))
    parts = ", ".join(f"{counts[s]} {s}" for s in order if s in counts)
    top = " ".join(f.get("message", "") for f in findings[:3])
    return f"Overall status: {status}. {len(findings)} finding(s): {parts}. Main issues: {top}"


def _call_gemini(prompt, api_key, model):
    """Call the Gemini API. Imported here so this module loads even if the package is missing."""
    from google import genai
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(model=model, contents=prompt)
    return (response.text or "").strip()


def summarize(analysis):
    """Return the AI summary, or the fallback text if anything goes wrong."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip()
    if not api_key or not model:
        return {"summary": fallback_summary(analysis), "source": "fallback",
                "error": "GEMINI_API_KEY or GEMINI_MODEL is not set"}
    try:
        text = _call_gemini(build_prompt(analysis), api_key, model)
        if not text:
            raise ValueError("empty response")
        return {"summary": text[:MAX_SUMMARY_CHARS], "source": "gemini", "error": None}
    except Exception as exc:  # any failure must not stop the report
        reason = f"{type(exc).__name__}: {exc}".replace(api_key, "***")[:300]
        return {"summary": fallback_summary(analysis), "source": "fallback", "error": reason}


def main():
    """Read data/analysis.json, write data/summary.json and print the result."""
    if not ANALYSIS_PATH.exists():
        raise SystemExit("data/analysis.json not found. Run python main.py first.")
    analysis = json.loads(ANALYSIS_PATH.read_text(encoding="utf-8"))
    result = summarize(analysis)
    result["analyzed_at"] = analysis.get("analyzed_at")  # lets the report check the summary matches
    SUMMARY_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("Source :", result["source"])
    if result["error"]:
        print("Reason :", result["error"])
    print("\n" + result["summary"])


if __name__ == "__main__":
    main()


    