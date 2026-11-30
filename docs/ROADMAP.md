# DBA-Pulse: December Development Roadmap

**Project:** DBA-Pulse (UNAI TECH Virtual Internship 2026, AI & Automation)
**Prepared:** 30 November 2026 (Phase 1, Day 14)
**Starting point:** the pipeline, SQLite database, FastAPI backend and dashboard are complete and tested (38 automated tests, 20 of 20 functional cases). See `docs/PROGRESS_REPORT.md`.

## 1. Milestones

| Week | Milestone | Main deliverables | Done when |
|---|---|---|---|
| 1 (1 to 7 Dec) | **AI summary and status cleanup** | `src/ai_summary.py` with the Gemini API (free tier) and a fallback text; API key in `.env`; summary shown in the report; one status vocabulary across analyzer, API and dashboard | Report contains a summary; with no internet or no key the fallback text appears; new tests pass |
| 2 (8 to 14 Dec) | **Charts and 7-day trend** | `src/charts.py` (storage chart, 7-day trend with matplotlib); a trend endpoint that reads history from SQLite; a chart on the dashboard | Trend shows the last 7 days from stored runs |
| 3 (15 to 21 Dec) | **PDF export and scheduling** | PDF report with ReportLab; status-update control in the dashboard; daily run with Windows Task Scheduler | PDF is created by one command; the pipeline runs on a schedule |
| 4 (22 to 31 Dec) | **Hardening and final demo** | Security and testing improvements, deployment preparation, final documentation and demo video | Checklist in sections 3 to 6 is complete |

Dates can move if work or study takes priority; the order of the milestones stays the same.

## 2. Remaining modules and advanced functions

| Item | Module or file | Priority |
|---|---|---|
| AI-written summary with fallback | `src/ai_summary.py` | Must Have |
| Storage chart and 7-day trend | `src/charts.py` | Should Have |
| PDF export | new module (ReportLab) | Should Have |
| Daily scheduling | Windows Task Scheduler running `main.py` | Should Have |
| Status update in the dashboard | `frontend/index.html` (uses the existing `PUT /runs/{id}/status`) | Should Have |
| Alerts by email or Telegram | new module | Could Have |
| Live read-only Oracle connection for the collector | `src/collector.py` | Could Have |

## 3. Required integrations

- **Gemini API (free tier):** called only from `ai_summary.py`; the key stays in `.env`, which Git ignores; a fallback text is used when the call fails.
- **SQLite history:** the trend and charts read stored runs through `database.py`.
- **Task Scheduler:** runs the pipeline each day.
- **Optional:** Oracle (read-only account) through a driver, replacing the sample CSV files.

## 4. Testing improvements

- Unit tests for `ai_summary.py` with a mocked API call, covering success, timeout and missing key.
- Tests for the chart and trend functions using a temporary database.
- A test for the new trend endpoint and for the unified status values.
- A browser smoke test for the dashboard (for example with Playwright), because it is only tested manually today.
- A coverage report to find untested code.
- Re-run `python day12_checks.py` after every API change.

## 5. Security enhancements

- Unify and validate the status values so the API and the pipeline agree.
- API key required for POST, PUT and DELETE endpoints.
- Maximum lengths for `area` and `message` in the Pydantic model.
- Keep secrets only in `.env`; run the secret search (`git grep`) before each push.
- Review dependency versions in `requirements.txt` and update them carefully.
- Restrict CORS if the dashboard is ever served from another origin.

## 6. Deployment preparation

- Pin and re-check `requirements.txt`; test installation from a fresh clone (done on Day 14, repeat before the final submission).
- Document the daily run with Task Scheduler, including the `.env` setup.
- Prepare a `Dockerfile` so the backend can run in a container.
- Final README with the installation steps, screenshots and the demo video link.

## 7. Risks and how to handle them

| Risk | Handling |
|---|---|
| Gemini free-tier limits or no internet | The fallback text keeps the report working |
| Little time in some weeks | Weeks 1 and 2 cover the Must Have and Should Have items first; Could Have items go last |
| Changes breaking existing features | Run the 38 tests and the 20 functional cases before every merge |
