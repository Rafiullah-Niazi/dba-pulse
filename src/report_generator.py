import base64
import json
import os
import sys
from html import escape

try:                                   # imported as src.report_generator (tests, API)
    from src import i18n
except ImportError:                    # started as a script: python src/report_generator.py
    import i18n

SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
COLORS = {
    "CRITICAL": "#c0392b",
    "HIGH": "#e67e22",
    "MEDIUM": "#d4ac0d",
    "LOW": "#27ae60",
}

# Styles of the report. Kept in a normal string (not an f-string), so CSS braces need no escaping.
# The language switch uses only CSS (hidden radio buttons), so the report needs no JavaScript.
# Logical properties (inline-start, inline-end) make the layout flip correctly for right-to-left languages.
REPORT_CSS = """
:root { --bg:#f3f6fb; --surface:#ffffff; --text:#0f172a; --muted:#64748b; --line:#e2e8f0;
        --soft:#eef4ff; --navy:#0f2a6b; --shadow:0 1px 2px rgba(15,23,42,.05),0 10px 28px rgba(15,23,42,.07);
        --font:Inter,"Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif;
        --font-ar:"Noto Sans Arabic","Vazirmatn","Segoe UI",Tahoma,Arial,sans-serif; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#0a1020; --surface:#111a2e; --text:#e6ebf5; --muted:#94a3b8; --line:#22304a; --soft:#15264d;
          --shadow:0 1px 2px rgba(0,0,0,.4),0 10px 28px rgba(0,0,0,.35); }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--text); font-family:var(--font); line-height:1.6;
       -webkit-font-smoothing:antialiased; }
.lang-radio { position:absolute; opacity:0; pointer-events:none; }
.shell { min-height:100vh; }

/* ---- Language switch: show only the chosen language ---- */
[data-l] { display:none; }
#lang-en:checked ~ .shell [data-l="en"], #lang-ps:checked ~ .shell [data-l="ps"], #lang-fa:checked ~ .shell [data-l="fa"] { display:inline; }
#lang-en:checked ~ .shell .sum-block[data-l="en"], #lang-ps:checked ~ .shell .sum-block[data-l="ps"],
#lang-fa:checked ~ .shell .sum-block[data-l="fa"] { display:block; }
#lang-ps:checked ~ .shell, #lang-fa:checked ~ .shell { direction:rtl; font-family:var(--font-ar); line-height:1.85; }
#lang-en:checked ~ .shell label[for="lang-en"], #lang-ps:checked ~ .shell label[for="lang-ps"],
#lang-fa:checked ~ .shell label[for="lang-fa"] { background:#fff; color:var(--navy); }
.lang-radio:focus-visible ~ .shell .langs { outline:3px solid #93c5fd; outline-offset:3px; }

.topbar { background:linear-gradient(135deg,#0f2a6b 0%,#1d4ed8 100%); color:#fff; padding:14px 32px;
          display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; }
.logo { display:flex; align-items:center; gap:10px; font-weight:800; font-size:1.15rem; letter-spacing:-.01em; direction:ltr; }
.logo svg { width:30px; height:30px; padding:5px; border-radius:9px; background:rgba(255,255,255,.18);
            stroke:#fff; fill:none; stroke-width:2.4; stroke-linecap:round; stroke-linejoin:round; }
.tools { display:flex; align-items:center; gap:16px; flex-wrap:wrap; }
.tagline { opacity:.85; font-size:.9rem; }
.langs { display:inline-flex; background:rgba(255,255,255,.16); border-radius:999px; padding:3px; gap:2px; }
.langs label { cursor:pointer; padding:5px 14px; border-radius:999px; font-size:.85rem; font-weight:700; color:#fff;
               font-family:var(--font-ar); line-height:1.5; user-select:none; }
.page { max-width:1000px; margin:0 auto; padding:28px 24px 12px; }
.hero { background:var(--surface); border:1px solid var(--line); border-inline-start:8px solid var(--status);
        border-radius:16px; padding:24px 28px; box-shadow:var(--shadow); }
h1 { margin:0 0 4px; font-size:1.75rem; letter-spacing:-.02em; line-height:1.3; }
.meta { color:var(--muted); font-size:.9rem; margin:0; }
.status { display:inline-block; margin-top:16px; padding:8px 20px; border-radius:999px; font-weight:800; font-size:1.05rem;
          letter-spacing:.01em; color:var(--status); background:color-mix(in srgb, var(--status) 13%, var(--surface));
          border:1px solid color-mix(in srgb, var(--status) 38%, transparent); }
.cards { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin:20px 0; }
.card { background:var(--surface); border:1px solid var(--line); padding:16px 12px; text-align:center;
        border-radius:14px; box-shadow:var(--shadow); }
.num { font-size:2.1rem; font-weight:800; line-height:1.2; letter-spacing:-.02em; }
.card div:last-child { color:var(--muted); font-weight:800; font-size:.76rem; letter-spacing:.09em; }
.summary { background:var(--soft); border:1px solid var(--line); border-inline-start:6px solid #2563eb; border-radius:14px;
           padding:16px 20px; margin:0 0 24px; }
.summary h2 { margin:0 0 6px; font-size:.78rem; text-transform:uppercase; letter-spacing:.09em; color:#2563eb; }
.summary p { margin:0; font-size:1rem; }
.chart { background:#fff; border:1px solid var(--line); border-radius:14px; box-shadow:var(--shadow); padding:12px; margin:0 0 24px; }
.chart img { display:block; width:100%; height:auto; }
.section { margin:6px 0 4px; font-size:1.15rem; letter-spacing:-.01em; }
.section-note { margin:0 0 12px; color:var(--muted); font-size:.88rem; }
.table-wrap { background:var(--surface); border:1px solid var(--line); border-radius:14px; box-shadow:var(--shadow); overflow:auto; }
table { border-collapse:collapse; width:100%; }
th, td { padding:12px 16px; text-align:start; vertical-align:top; }
th { background:var(--navy); color:#fff; font-size:.75rem; text-transform:uppercase; letter-spacing:.08em; white-space:nowrap; }
td { border-top:1px solid var(--line); }
td:first-child { font-weight:800; letter-spacing:.04em; white-space:nowrap; }
tr:nth-child(even) td { background:color-mix(in srgb, var(--soft) 45%, transparent); }
tr:hover td { background:var(--soft); }
bdi { unicode-bidi:isolate; }
.foot { text-align:center; color:var(--muted); font-size:.82rem; padding:20px 16px 34px; }
@media (max-width:720px) {
  .topbar { padding:14px 16px; } .page { padding:18px 14px 8px; } .hero { padding:18px; }
  h1 { font-size:1.35rem; } .cards { grid-template-columns:repeat(2,1fr); } th, td { padding:10px; }
  .tagline { display:none; }
}
@media print {
  * { -webkit-print-color-adjust:exact; print-color-adjust:exact; }
  body { background:#fff; } .hero, .card, .table-wrap, .chart { box-shadow:none; } tr { page-break-inside:avoid; }
  .langs { display:none; }
}
"""

LOGO_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12h4l2-6 4 12 2-6h6"/></svg>'


def tr3(texts):
    """Wrap one text per language. The text is escaped here, so callers pass plain text."""
    return "".join(f"<span data-l='{lang}' lang='{i18n.HTML_LANG[lang]}'>{escape(str(texts[lang]))}</span>"
                   for lang in i18n.LANGS)


def tr(key):
    """A report text in all three languages (only the chosen one is visible)."""
    return tr3({lang: i18n.REPORT[key][lang] for lang in i18n.LANGS})


def load_analysis(path):
    """Load and validate the analysis JSON file."""
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Analysis file not found: {path}. Run the analyzer first."
        )
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError:
        raise ValueError(f"Analysis file is not valid JSON: {path}")

    if not isinstance(data, dict):
        raise ValueError("Invalid analysis file: expected a JSON object.")
    if "overall_status" not in data:
        raise ValueError("Invalid analysis file: 'overall_status' is missing.")
    if not isinstance(data.get("findings"), list):
        raise ValueError("Invalid analysis file: 'findings' list is missing.")
    return data


def load_summary(path, analyzed_at):
    """Return the summary data if the file exists and belongs to this analysis, otherwise None."""
    if not analyzed_at or not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            summary = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(summary, dict) or not (summary.get("summary") or summary.get("summaries")):
        return None
    if summary.get("analyzed_at") != analyzed_at:
        return None  # an old summary from a previous run
    return summary


def pick_summary(summary, analysis, lang):
    """Summary for one language: from the file, or the automatic text if that language is missing."""
    if not summary:
        return None
    entry = (summary.get("summaries") or {}).get(lang)
    if lang == "en" and not entry and summary.get("summary"):
        entry = {"summary": summary["summary"], "source": summary.get("source")}
    if entry and entry.get("summary"):
        return entry
    return {"summary": i18n.fallback_summary(analysis or {}, lang), "source": "fallback"}


def load_chart(path):
    """Return the chart PNG as base64 text (so the report stays one file), or None if there is no chart."""
    try:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    except OSError:
        return None


def sort_findings(findings):
    """Most severe findings first."""
    def rank(f):
        sev = str(f.get("severity", "LOW")).upper()
        return SEVERITY_ORDER.index(sev) if sev in SEVERITY_ORDER else len(SEVERITY_ORDER)
    return sorted(findings, key=rank)


def build_summary_cards(data):
    counts = data.get("finding_counts", {})
    cards = ""
    for sev in SEVERITY_ORDER:
        labels = {lang: i18n.severity_label(sev, lang) for lang in i18n.LANGS}
        cards += (
            f"<div class='card' style='border-top:5px solid {COLORS[sev]}'>"
            f"<div class='num'>{int(counts.get(sev, 0))}</div>"
            f"<div>{tr3(labels)}</div></div>"
        )
    return cards


def build_summary_box(summary, analysis=None):
    """Box with the plain-language summary in all languages (empty text if there is no summary)."""
    if not summary:
        return ""
    blocks = ""
    for lang in i18n.LANGS:
        item = pick_summary(summary, analysis, lang)
        key = "summary_ai" if item.get("source") == "gemini" else "summary_auto"
        blocks += (f"<div class='sum-block' data-l='{lang}' lang='{i18n.HTML_LANG[lang]}'>"
                   f"<h2>{escape(i18n.REPORT[key][lang])}</h2><p>{escape(str(item['summary']))}</p></div>")
    return f"<div class='summary'>{blocks}</div>"


def build_chart_box(chart_b64):
    """Tablespace trend chart (empty text if there is no chart)."""
    if not chart_b64:
        return ""
    return (f"<h2 class='section'>{tr('trend')}</h2>"
            f"<div class='chart'><img alt='{escape(i18n.REPORT['trend_alt']['en'])}' "
            f"src='data:image/png;base64,{chart_b64}'></div>")


def build_rows(findings):
    if not findings:
        return f"<tr><td colspan='3'>{tr('healthy')}</td></tr>"
    rows = ""
    for f in sort_findings(findings):
        sev = str(f.get("severity", "LOW")).upper()
        color = COLORS.get(sev, "#7f8c8d")
        area = str(f.get("area", "General"))
        message = str(f.get("message", ""))
        rows += (
            "<tr>"
            f"<td style='color:{color};font-weight:bold'>{tr3({l: i18n.severity_label(sev, l) for l in i18n.LANGS})}</td>"
            f"<td>{tr3({l: i18n.area_label(area, l) for l in i18n.LANGS})}</td>"
            f"<td>{tr3({l: i18n.localize_message(message, l) for l in i18n.LANGS})}</td>"
            "</tr>\n"
        )
    return rows


def _meta(data):
    """'Data collected: ... | Analyzed: ...' in all languages. Timestamps stay left-to-right."""
    collected = escape(str(data.get("collected_at", "N/A")))
    analyzed = escape(str(data.get("analyzed_at", "N/A")))
    out = ""
    for lang in i18n.LANGS:
        out += (f"<span data-l='{lang}' lang='{i18n.HTML_LANG[lang]}'>{escape(i18n.REPORT['collected'][lang])}: "
                f"<bdi dir='ltr'>{collected}</bdi> | {escape(i18n.REPORT['analyzed'][lang])}: "
                f"<bdi dir='ltr'>{analyzed}</bdi></span>")
    return out


def build_html(data, summary=None, chart_b64=None, lang="en"):
    status = str(data.get("overall_status", "UNKNOWN")).upper()
    status_color = COLORS.get(status, "#7f8c8d")
    lang = lang if lang in i18n.LANGS else "en"
    status_line = tr3({l: f"{i18n.REPORT['overall'][l]}: {i18n.severity_label(status, l)}" for l in i18n.LANGS})
    radios = "".join(
        f"<input class='lang-radio' type='radio' name='lang' id='lang-{l}' aria-label='{escape(i18n.NAMES[l])}'"
        f"{' checked' if l == lang else ''}>" for l in i18n.LANGS)
    buttons = "".join(f"<label for='lang-{l}'>{escape(i18n.NAMES[l])}</label>" for l in i18n.LANGS)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DBA-Pulse Report</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+Arabic:wght@400;600;800&display=swap">
<style>{REPORT_CSS}</style>
</head>
<body>
{radios}
<div class="shell">
<header class="topbar">
  <div class="logo">{LOGO_SVG}<span>DBA-Pulse</span></div>
  <div class="tools"><span class="tagline">{tr('tagline')}</span>
  <div class="langs" role="group" aria-label="Language">{buttons}</div></div>
</header>
<main class="page">
<section class="hero" style="--status:{status_color}">
<h1>{tr('title')}</h1>
<p class="meta">{_meta(data)}</p>
<div class="status">{status_line}</div>
</section>
<div class="cards">{build_summary_cards(data)}</div>
{build_summary_box(summary, data)}
{build_chart_box(chart_b64)}
<h2 class="section">{tr('findings')}</h2>
<p class="section-note">{tr('findings_note')}</p>
<div class="table-wrap">
<table>
<tr><th>{tr('col_severity')}</th><th>{tr('col_area')}</th><th>{tr('col_finding')}</th></tr>
{build_rows(data['findings'])}
</table>
</div>
</main>
<footer class="foot">{tr('footer')}</footer>
</div>
</body>
</html>"""


def generate_report(analysis_path="data/analysis.json",
                    output_path="data/report.html",
                    summary_path="data/summary.json",
                    chart_path="data/tablespace_trend.png",
                    lang=None):
    """Build the report. lang is the language shown first; the other two are one click away."""
    data = load_analysis(analysis_path)
    summary = load_summary(summary_path, data.get("analyzed_at"))
    lang = lang or os.getenv("DBA_PULSE_REPORT_LANG", "en")
    html = build_html(data, summary, load_chart(chart_path), lang)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    return output_path


if __name__ == "__main__":
    try:
        path = generate_report()
        print(f"Report saved to {path}")
    except (FileNotFoundError, ValueError) as e:
        print(f"ERROR: {e}")
        sys.exit(1)
