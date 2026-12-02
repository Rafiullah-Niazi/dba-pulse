import base64
import json
import os
import sys
from html import escape

SEVERITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
COLORS = {
    "CRITICAL": "#c0392b",
    "HIGH": "#e67e22",
    "MEDIUM": "#d4ac0d",
    "LOW": "#27ae60",
}

# Styles of the report. Kept in a normal string (not an f-string), so CSS braces need no escaping.
REPORT_CSS = """
:root { --bg:#f3f6fb; --surface:#ffffff; --text:#0f172a; --muted:#64748b; --line:#e2e8f0;
        --soft:#eef4ff; --navy:#0f2a6b; --shadow:0 1px 2px rgba(15,23,42,.05),0 10px 28px rgba(15,23,42,.07); }
@media (prefers-color-scheme: dark) {
  :root { --bg:#0a1020; --surface:#111a2e; --text:#e6ebf5; --muted:#94a3b8; --line:#22304a; --soft:#15264d;
          --shadow:0 1px 2px rgba(0,0,0,.4),0 10px 28px rgba(0,0,0,.35); }
}
* { box-sizing: border-box; }
body { margin:0; font-family: Inter,"Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif;
       background:var(--bg); color:var(--text); line-height:1.55; -webkit-font-smoothing:antialiased; }
.topbar { background:linear-gradient(135deg,#0f2a6b 0%,#1d4ed8 100%); color:#fff; padding:16px 32px;
          display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; }
.logo { display:flex; align-items:center; gap:10px; font-weight:800; font-size:1.15rem; letter-spacing:-.01em; }
.logo svg { width:30px; height:30px; padding:5px; border-radius:9px; background:rgba(255,255,255,.18);
            stroke:#fff; fill:none; stroke-width:2.4; stroke-linecap:round; stroke-linejoin:round; }
.tagline { opacity:.85; font-size:.9rem; }
.page { max-width:1000px; margin:0 auto; padding:28px 24px 12px; }
.hero { background:var(--surface); border:1px solid var(--line); border-left:8px solid var(--status);
        border-radius:16px; padding:24px 28px; box-shadow:var(--shadow); }
h1 { margin:0 0 4px; font-size:1.75rem; letter-spacing:-.02em; line-height:1.2; }
.meta { color:var(--muted); font-size:.9rem; margin:0; }
.status { display:inline-block; margin-top:16px; padding:8px 20px; border-radius:999px; font-weight:800; font-size:1.05rem;
          letter-spacing:.01em; color:var(--status); background:color-mix(in srgb, var(--status) 13%, var(--surface));
          border:1px solid color-mix(in srgb, var(--status) 38%, transparent); }
.cards { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin:20px 0; }
.card { background:var(--surface); border:1px solid var(--line); padding:16px 12px; text-align:center;
        border-radius:14px; box-shadow:var(--shadow); }
.num { font-size:2.1rem; font-weight:800; line-height:1.2; letter-spacing:-.02em; }
.card div:last-child { color:var(--muted); font-weight:800; font-size:.76rem; letter-spacing:.09em; }
.summary { background:var(--soft); border:1px solid var(--line); border-left:6px solid #2563eb; border-radius:14px;
           padding:16px 20px; margin:0 0 24px; }
.summary h2 { margin:0 0 6px; font-size:.78rem; text-transform:uppercase; letter-spacing:.09em; color:#2563eb; }
.summary p { margin:0; font-size:1rem; }
.chart { background:#fff; border:1px solid var(--line); border-radius:14px; box-shadow:var(--shadow); padding:12px; margin:0 0 24px; }
.chart img { display:block; width:100%; height:auto; }
.section { margin:6px 0 4px; font-size:1.15rem; letter-spacing:-.01em; }
.section-note { margin:0 0 12px; color:var(--muted); font-size:.88rem; }
.table-wrap { background:var(--surface); border:1px solid var(--line); border-radius:14px; box-shadow:var(--shadow); overflow:auto; }
table { border-collapse:collapse; width:100%; }
th, td { padding:12px 16px; text-align:left; vertical-align:top; }
th { background:var(--navy); color:#fff; font-size:.75rem; text-transform:uppercase; letter-spacing:.08em; white-space:nowrap; }
td { border-top:1px solid var(--line); }
td:first-child { font-weight:800; letter-spacing:.04em; white-space:nowrap; }
tr:nth-child(even) td { background:color-mix(in srgb, var(--soft) 45%, transparent); }
tr:hover td { background:var(--soft); }
.foot { text-align:center; color:var(--muted); font-size:.82rem; padding:20px 16px 34px; }
@media (max-width:720px) {
  .topbar { padding:14px 16px; } .page { padding:18px 14px 8px; } .hero { padding:18px; }
  h1 { font-size:1.35rem; } .cards { grid-template-columns:repeat(2,1fr); } th, td { padding:10px; }
}
@media print {
  * { -webkit-print-color-adjust:exact; print-color-adjust:exact; }
  body { background:#fff; } .hero, .card, .table-wrap { box-shadow:none; } tr { page-break-inside:avoid; }
}
"""

LOGO_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12h4l2-6 4 12 2-6h6"/></svg>'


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
    """Return the AI summary if the file exists and belongs to this analysis, otherwise None."""
    if not analyzed_at or not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            summary = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(summary, dict) or not summary.get("summary"):
        return None
    if summary.get("analyzed_at") != analyzed_at:
        return None  # an old summary from a previous run
    return summary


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
        cards += (
            f"<div class='card' style='border-top:5px solid {COLORS[sev]}'>"
            f"<div class='num'>{int(counts.get(sev, 0))}</div>"
            f"<div>{sev}</div></div>"
        )
    return cards


def build_summary_box(summary):
    """Box with the plain-English summary (empty text if there is no summary)."""
    if not summary:
        return ""
    label = "AI summary (Gemini)" if summary.get("source") == "gemini" else "Summary (automatic text)"
    return (
        "<div class='summary'>"
        f"<h2>{escape(label)}</h2>"
        f"<p>{escape(str(summary['summary']))}</p>"
        "</div>"
    )


def build_chart_box(chart_b64):
    """Tablespace trend chart (empty text if there is no chart)."""
    if not chart_b64:
        return ""
    return ("<h2 class='section'>Tablespace usage trend</h2>"
            "<div class='chart'><img alt='Tablespace usage over the last days' "
            f"src='data:image/png;base64,{chart_b64}'></div>")


def build_rows(findings):
    if not findings:
        return "<tr><td colspan='3'>No findings. Database looks healthy.</td></tr>"
    rows = ""
    for f in sort_findings(findings):
        sev = str(f.get("severity", "LOW")).upper()
        color = COLORS.get(sev, "#7f8c8d")
        rows += (
            "<tr>"
            f"<td style='color:{color};font-weight:bold'>{escape(sev)}</td>"
            f"<td>{escape(str(f.get('area', 'General')))}</td>"
            f"<td>{escape(str(f.get('message', '')))}</td>"
            "</tr>\n"
        )
    return rows


def build_html(data, summary=None, chart_b64=None):
    status = str(data.get("overall_status", "UNKNOWN")).upper()
    status_color = COLORS.get(status, "#7f8c8d")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DBA-Pulse Report</title>
<style>{REPORT_CSS}</style>
</head>
<body>
<header class="topbar">
  <div class="logo">{LOGO_SVG}<span>DBA-Pulse</span></div>
  <div class="tagline">Automated database health report</div>
</header>
<main class="page">
<section class="hero" style="--status:{status_color}">
<h1>DBA-Pulse Daily Health Report</h1>
<p class="meta">Data collected: {escape(str(data.get('collected_at', 'N/A')))}
 | Analyzed: {escape(str(data.get('analyzed_at', 'N/A')))}</p>
<div class="status">Overall status: {escape(status)}</div>
</section>
<div class="cards">{build_summary_cards(data)}</div>
{build_summary_box(summary)}
{build_chart_box(chart_b64)}
<h2 class="section">Findings</h2>
<p class="section-note">Sorted from the most to the least serious.</p>
<div class="table-wrap">
<table>
<tr><th>Severity</th><th>Area</th><th>Finding</th></tr>
{build_rows(data['findings'])}
</table>
</div>
</main>
<footer class="foot">Generated by DBA-Pulse | UNAI TECH Virtual Internship 2026</footer>
</body>
</html>"""


def generate_report(analysis_path="data/analysis.json",
                    output_path="data/report.html",
                    summary_path="data/summary.json",
                    chart_path="data/tablespace_trend.png"):
    data = load_analysis(analysis_path)
    summary = load_summary(summary_path, data.get("analyzed_at"))
    html = build_html(data, summary, load_chart(chart_path))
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
