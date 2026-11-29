"""
DBA-Pulse - Day 12 functional test runner.
Sends REAL requests to the running API and writes the report from the ACTUAL results.
Usage (server must be running):  python day12_checks.py
Output: docs/testing/Day12_Testing_Report.html  and  docs/testing/test_results.md
"""
import datetime
import html
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
REPO = "https://github.com/Rafiullah-Niazi/dba-pulse"
results = []
created = set()


def call(method, path, body=None, raw=None):
    data, headers = None, {}
    if raw is not None:
        data, headers = raw.encode(), {"Content-Type": "application/json"}
    elif body is not None:
        data, headers = json.dumps(body).encode(), {"Content-Type": "application/json"}
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # server off, etc.
        return None, str(e)


def js(txt):
    try:
        return json.loads(txt)
    except Exception:
        return None


def record(tc, module, scenario, inp, expected, actual, ok):
    results.append(dict(id=tc, module=module, scenario=scenario, inp=inp,
                        expected=expected, actual=actual, status="Pass" if ok else "Fail"))
    print(f"{tc:6} {'PASS' if ok else 'FAIL'}  {scenario}  -> {actual}")


def new_run(msg="Day12 test", status="OK", sev="LOW", area="Tablespace"):
    body = {"overall_status": status,
            "findings": [{"area": area, "severity": sev, "message": msg}]}
    code, txt = call("POST", "/runs", body)
    data = js(txt)
    rid = data.get("run_id") if isinstance(data, dict) else None
    if rid is not None:
        created.add(rid)
    return code, txt, rid


def main():
    code, _ = call("GET", "/runs?limit=1")
    if code is None:
        print("Cannot reach the backend. Start it first:  python -m uvicorn src.api:app --reload")
        sys.exit(1)

    # TC-01 list runs
    code, txt = call("GET", "/runs?limit=20")
    d = js(txt)
    is_list = isinstance(d, list) or (isinstance(d, dict) and any(isinstance(v, list) for v in d.values()))
    record("TC-01", "API", "List runs", "GET /runs?limit=20", "200 and a list of runs",
           f"HTTP {code}, list={is_list}", code == 200 and is_list)

    # TC-02 create valid run
    code, txt, rid = new_run()
    record("TC-02", "API", "Create valid run",
           "status OK, finding Tablespace/LOW/'Day12 test'", "200/201 and a run_id",
           f"HTTP {code}, run_id={rid}", code in (200, 201) and rid is not None)

    # TC-03 read back findings (database check)
    if rid is not None:
        code, txt = call("GET", f"/runs/{rid}/findings")
        ok = code == 200 and "Day12 test" in json.dumps(js(txt), ensure_ascii=False)
        record("TC-03", "Database", "Created data is stored and returned",
               f"GET /runs/{rid}/findings", "200 and the same finding text",
               f"HTTP {code}, text found={ok}", ok)
    else:
        record("TC-03", "Database", "Created data is stored and returned", "-", "200 and same text",
               "Skipped: TC-02 failed", False)

    # TC-04 invalid status
    code, _ = call("POST", "/runs", {"overall_status": "BAD",
                   "findings": [{"area": "A", "severity": "LOW", "message": "m"}]})
    record("TC-04", "API", "Invalid overall_status", "overall_status='BAD'", "422", f"HTTP {code}", code == 422)

    # TC-05 invalid severity
    code, _ = call("POST", "/runs", {"overall_status": "OK",
                   "findings": [{"area": "A", "severity": "URGENT", "message": "m"}]})
    record("TC-05", "API", "Invalid severity", "severity='URGENT'", "422", f"HTTP {code}", code == 422)

    # TC-06 empty message
    code, txt, r = new_run(msg="")
    record("TC-06", "API", "Empty message", "message=''", "400 or 422 (rejected)", f"HTTP {code}", code in (400, 422))

    # TC-07 whitespace-only message
    code, txt, r = new_run(msg="   ")
    record("TC-07", "API", "Whitespace-only message", "message='   '", "400 or 422 (rejected)",
           f"HTTP {code}" + (f" (accepted, run_id={r})" if r else ""), code in (400, 422))

    # TC-08 empty findings list
    code, txt = call("POST", "/runs", {"overall_status": "OK", "findings": []})
    d = js(txt)
    if isinstance(d, dict) and d.get("run_id") is not None:
        created.add(d["run_id"])
    record("TC-08", "API", "Empty findings list", "findings=[]", "No server error (accepted or clean 4xx)",
           f"HTTP {code}", code is not None and code < 500)

    # TC-09 missing findings
    code, _ = call("POST", "/runs", {"overall_status": "OK"})
    record("TC-09", "API", "Missing findings field", "body without findings", "No server error (accepted or 422)",
           f"HTTP {code}", code is not None and code < 500)
    d = js(_)
    if isinstance(d, dict) and d.get("run_id") is not None:
        created.add(d["run_id"])

    # TC-10 / TC-11 not found
    code, _ = call("GET", "/runs/999999/findings")
    record("TC-10", "API", "Findings of a missing run", "GET /runs/999999/findings", "404", f"HTTP {code}", code == 404)
    code, _ = call("DELETE", "/runs/999999")
    record("TC-11", "API", "Delete a missing run", "DELETE /runs/999999", "404", f"HTTP {code}", code == 404)

    # TC-12..14 limit validation
    code, _ = call("GET", "/runs?limit=abc")
    record("TC-12", "API", "Non-numeric limit", "GET /runs?limit=abc", "422", f"HTTP {code}", code == 422)
    code, _ = call("GET", "/runs?limit=0")
    record("TC-13", "API", "Limit = 0", "GET /runs?limit=0", "No server error (200 or 422)",
           f"HTTP {code}", code is not None and code < 500)
    code, _ = call("GET", "/runs?limit=-5")
    record("TC-14", "API", "Negative limit", "GET /runs?limit=-5", "No server error (200 or 422)",
           f"HTTP {code}", code is not None and code < 500)

    # TC-15 HTML in message is stored as plain text
    payload = "<b>hi</b><script>alert(1)</script>"
    code, txt, r = new_run(msg=payload)
    ok = False
    if r is not None:
        c2, t2 = call("GET", f"/runs/{r}/findings")
        ok = c2 == 200 and payload in json.dumps(js(t2), ensure_ascii=False)
    record("TC-15", "API/Security", "HTML text in message", payload,
           "Stored and returned as plain text (page escapes it with esc())", f"HTTP {code}, round-trip={ok}", ok)

    # TC-16 very long message
    code, txt, r = new_run(msg="x" * 2000)
    record("TC-16", "API", "Very long message (2000 chars)", "message = 2000 x 'x'", "No server error",
           f"HTTP {code}", code is not None and code < 500)

    # TC-17 delete removes run and findings
    code, txt, r = new_run(msg="to delete")
    if r is not None:
        dc, _ = call("DELETE", f"/runs/{r}")
        gc, _ = call("GET", f"/runs/{r}/findings")
        created.discard(r)
        record("TC-17", "Database", "Delete removes run", f"DELETE /runs/{r}, then GET findings",
               "Delete 200/204, then findings return 404", f"DELETE HTTP {dc}, GET HTTP {gc}",
               dc in (200, 204) and gc == 404)
    else:
        record("TC-17", "Database", "Delete removes run", "-", "-", "Skipped: create failed", False)

    # TC-18 invalid JSON
    code, _ = call("POST", "/runs", raw="{not json")
    record("TC-18", "API", "Malformed JSON body", "{not json", "422 (or 400)", f"HTTP {code}", code in (400, 422))

    # TC-19 dashboard served
    code, txt = call("GET", "/app/")
    record("TC-19", "Frontend", "Dashboard is served", "GET /app/", "200 and the dashboard HTML",
           f"HTTP {code}, 'DBA-Pulse' in page={'DBA-Pulse' in txt}", code == 200 and "DBA-Pulse" in txt)

    # TC-20 regression: automated test suite
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
                           capture_output=True, text=True, timeout=180)
        out = p.stderr + p.stdout
        m = re.search(r"Ran (\d+) tests?", out)
        n = m.group(1) if m else "?"
        record("TC-20", "Regression", "Full automated test suite",
               "python -m unittest discover -s tests", "All tests OK",
               f"Ran {n} tests, " + ("OK" if p.returncode == 0 else "FAILED"), p.returncode == 0 and m is not None)
    except Exception as e:
        record("TC-20", "Regression", "Full automated test suite", "unittest discover", "All tests OK",
               f"Could not run: {e}", False)

    # cleanup of test data created by this script
    for rid in list(created):
        call("DELETE", f"/runs/{rid}")

    write_reports()


def write_reports():
    os.makedirs("docs/testing", exist_ok=True)
    total = len(results)
    passed = sum(r["status"] == "Pass" for r in results)
    failed = [r for r in results if r["status"] == "Fail"]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    manual = [
        ("M-01", "Frontend", "Runs table loads from database", "Open /app/", "Pass - Day 11 Screenshot 1"),
        ("M-02", "Frontend", "Create run from the form", "Fill form, click Create run",
         "Pass - Day 11 Screenshot 3 (run id 10)"),
    ]
    pending = [
        "UI behaviours (View, Delete with confirmation, empty-field validation, backend-stopped message, "
        "double-click) are implemented but were not re-executed in this run; they need manual re-test.",
        "No automated browser (UI) tests; the frontend is tested manually only.",
    ]

    # markdown
    md = [f"# Day 12 - Testing Report (DBA-Pulse)\n", f"Run date: {now}  \nRepo: {REPO}\n",
          f"**Executed:** {total} | **Pass:** {passed} | **Fail:** {len(failed)}\n",
          "| ID | Module | Scenario | Input | Expected | Actual | Status |", "|---|---|---|---|---|---|---|"]
    for r in results:
        md.append(f"| {r['id']} | {r['module']} | {r['scenario']} | {r['inp']} | {r['expected']} | "
                  f"{r['actual']} | {r['status']} |".replace("\n", " "))
    md.append("\n## Bugs identified\n")
    md += [f"- {r['id']}: {r['scenario']} - expected {r['expected']}, got {r['actual']}" for r in failed] or ["- None"]
    md.append("\n## Pending issues\n")
    md += [f"- {p}" for p in pending]
    with open("docs/testing/test_results.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    # html (open in browser -> Ctrl+P -> Save as PDF)
    e = html.escape
    rows = "".join(
        f"<tr><td>{e(r['id'])}</td><td>{e(r['module'])}</td><td>{e(r['scenario'])}</td><td>{e(r['inp'])}</td>"
        f"<td>{e(r['expected'])}</td><td>{e(r['actual'])}</td>"
        f"<td class='{r['status']}'>{r['status']}</td></tr>" for r in results)
    mrows = "".join("<tr>" + "".join(f"<td>{e(x)}</td>" for x in m) + "</tr>" for m in manual)
    bugs = "".join(
        f"<tr><td>BUG-{i+1}</td><td>{e(r['id'])}</td><td>{e(r['scenario'])}: expected {e(r['expected'])}, "
        f"got {e(r['actual'])}</td><td>Open - to be fixed and retested</td></tr>"
        for i, r in enumerate(failed)) or "<tr><td colspan='4'>No failures in this run.</td></tr>"
    pend = "".join(f"<li>{e(p)}</li>" for p in pending)
    page = f"""<!doctype html><html><head><meta charset="utf-8"><title>Day 12 Testing Report</title>
<style>body{{font-family:Arial,sans-serif;margin:30px;font-size:12px}}h1{{color:#1f3a5f}}h2{{color:#1f3a5f;margin-top:22px}}
table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #bbb;padding:5px;text-align:left;vertical-align:top}}
th{{background:#1f3a5f;color:#fff}}.Pass{{color:#0a7d2c;font-weight:bold}}.Fail{{color:#c00;font-weight:bold}}</style></head><body>
<h1>Day 12 - Functional Testing &amp; Debugging</h1>
<p>UNAI TECH Virtual Internship 2026 - Phase 1 (AI &amp; Automation)<br>Intern: Rafiullah Niazi | Project: DBA-Pulse<br>
GitHub: {REPO}<br>Test run: {now}</p>
<h2>1. Objective and scope</h2>
<p>Test the DBA-Pulse FastAPI backend, SQLite database operations, input validation, error handling, the dashboard
and the existing test suite (regression). Requests were sent to the live server by the script day12_checks.py;
the results below are the actual responses.</p>
<h2>2. Test types used</h2>
<p>Functional testing (API requests and responses), input validation, database operation checks, integration
testing (API + database), system check (dashboard served), regression testing (full automated suite), and manual testing (UI).</p>
<h2>3. Summary</h2>
<p>Executed: <b>{total}</b> &nbsp; Passed: <b class="Pass">{passed}</b> &nbsp; Failed: <b class="Fail">{len(failed)}</b></p>
<h2>4. Test cases (automated run)</h2>
<table><tr><th>ID</th><th>Module</th><th>Scenario</th><th>Input</th><th>Expected</th><th>Actual</th><th>Status</th></tr>{rows}</table>
<h2>5. Manual UI tests (evidence from Day 11)</h2>
<table><tr><th>ID</th><th>Module</th><th>Scenario</th><th>Action</th><th>Result</th></tr>{mrows}</table>
<h2>6. Bugs identified</h2>
<table><tr><th>Bug</th><th>Test</th><th>Description</th><th>Status</th></tr>{bugs}</table>
<h2>7. Pending issues</h2><ul>{pend}</ul>
<h2>8. Conclusion</h2>
<p>All results above come from executed tests. Failed cases are listed as bugs and will be fixed, retested,
and the regression suite re-run so that existing features stay unaffected.</p>
</body></html>"""
    with open("docs/testing/Day12_Testing_Report.html", "w", encoding="utf-8") as f:
        f.write(page)
    print(f"\nExecuted {total}, Pass {passed}, Fail {len(failed)}")
    print("Report written: docs/testing/Day12_Testing_Report.html (open it, Ctrl+P, Save as PDF)")


if __name__ == "__main__":
    main()
