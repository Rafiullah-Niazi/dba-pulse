# DBA-Pulse

Automated database health monitoring and reporting, with an AI-written summary in English, Pashto and Dari.

DBA-Pulse collects database health data (backups, tablespaces, sessions, error log), applies risk rules, stores every run in SQLite and builds a clear report. The Gemini API writes a short summary for managers. Results are available through a REST API, a responsive three-language dashboard, an HTML report with a 7-day tablespace chart, and a PDF report.

Built for the UNAI TECH Virtual Internship 2026 (AI & Automation).

**Links:** [Progress report](docs/PROGRESS_REPORT.md) | [Roadmap](docs/ROADMAP.md) | [Demo video](ADD_VIDEO_LINK_HERE)

## Features

- **Pipeline:** `python main.py` runs collector, analyzer, database save, AI summary, chart, HTML report and PDF.
- **Risk rules:** failed or old backups, tablespace usage, session peak, blocked sessions and error-log severity; every finding is CRITICAL, HIGH, MEDIUM or LOW.
- **Database:** SQLite with full create, read, update and delete, and an index on `findings(run_id)`.
- **API:** FastAPI, 9 endpoints, input validation, Swagger documentation.
- **Dashboard:** key figures, severity bar, search, findings popup, status change, delete, light and dark theme, phone layout.
- **Languages:** English, Pashto and Dari (right-to-left) in the dashboard and the HTML report. Stored data stays in English.
- **AI summary:** Gemini, with an automatic text if the AI is not available.
- **Reports:** HTML (three languages, chart) and PDF (English).
- **Automation:** `scripts/run_daily.bat` for a daily run with Windows Task Scheduler.
- **Quality:** 76 automated tests and 20 functional test cases.

![Architecture](docs/architecture.png)

## Quick start (Windows)

```powershell
git clone https://github.com/Rafiullah-Niazi/dba-pulse.git
cd dba-pulse
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/make_sample_data.py
python main.py
```

Open `data/report.html` for the report. For the AI summary, copy `.env.example` to `.env` and add `GEMINI_API_KEY` and `GEMINI_MODEL`. The `.env` file is ignored by Git. Without a key the report still works and uses the automatic text.

Start the API and the dashboard:

```powershell
python -m uvicorn src.api:app --reload
```

Dashboard: http://127.0.0.1:8000/app/ | API documentation: http://127.0.0.1:8000/docs

Run the tests (the server must be running for the second command):

```powershell
python -m unittest discover -s tests -p "test_*.py"
python day12_checks.py
```

## API

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/` | Health check |
| GET | `/runs` | List latest runs |
| GET | `/runs/{id}` | One run |
| GET | `/runs/{id}/findings` | Findings (`?lang=ps` or `?lang=fa` adds `message_local`) |
| POST | `/runs` | Create a run with findings |
| PUT | `/runs/{id}/status` | Change the overall status |
| DELETE | `/runs/{id}` | Delete a run and its findings |
| GET | `/report` | Latest HTML report |
| GET | `/report/pdf` | Latest PDF report |

Details: [docs/api.md](docs/api.md). Database: [docs/database.md](docs/database.md).

## Project structure

```
dba-pulse/
├── main.py                  runs the pipeline
├── src/
│   ├── collector.py         reads and cleans the data
│   ├── analyzer.py          risk rules and severity
│   ├── database.py          SQLite storage
│   ├── api.py               FastAPI backend
│   ├── ai_summary.py        Gemini summary (en, ps, fa) with fallback
│   ├── charts.py            7-day tablespace chart
│   ├── report_generator.py  HTML report
│   ├── pdf_export.py        PDF report
│   └── i18n.py              translations
├── frontend/index.html      dashboard
├── tests/                   automated tests
├── scripts/                 sample data, demo, run_daily.bat
├── docs/                    documentation, diagram, screenshots
├── data/                    sample CSV files (generated files are ignored)
├── day12_checks.py          20 functional test cases
├── .env.example             template for the Gemini key
└── requirements.txt
```

## Testing

76 automated tests (unit, integration, regression) and 20 functional test cases on the live API all pass. The tests never call the Gemini API.

## Known limits and next steps

The collector reads sample CSV files, the PDF is English only, and the Pashto and Dari texts should be reviewed by a native speaker. Next: rule limits in `config/config.yaml`, login, a read-only live Oracle collector, alerts and browser tests. See [docs/ROADMAP.md](docs/ROADMAP.md).

## Author

Rafiullah Niazi, Kabul, Afghanistan
