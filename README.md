# DBA-Pulse

Database health monitoring pipeline for DBAs.

DBA-Pulse reads database health data (backup, tablespace, sessions and error log), checks it against simple risk rules, saves every run in SQLite and builds an HTML report. A FastAPI backend and a web dashboard let you list, view, create and delete runs in the browser. Next steps: a short plain-English summary written by the Gemini API (free tier), charts with a 7-day trend, and PDF export.

Built as part of the UNAI TECH Virtual Internship 2026 (AI & Automation).

**Project review (Day 14):** [Progress report](docs/PROGRESS_REPORT.md) | [December roadmap](docs/ROADMAP.md) | [Demo video](ADD_VIDEO_LINK_HERE)

## Current Status (Phase 1, Day 14)

| Step | Module | Board tasks | Status |
|------|--------|-------------|--------|
| 1 | Setup, repository, sample data | T1 to T3 | Done |
| 2 | `collector.py` | T4 | Done (Day 5) |
| 3 | `analyzer.py` (risk rules) and tests | T5, T6 | Done (Day 6) |
| 4 | `report_generator.py` (HTML report) and tests | T10 (first version) | Done (Day 8) |
| 5 | `database.py` (SQLite, CRUD) and tests | T7 (storage) | Done (Day 9) |
| 6 | `api.py` (FastAPI backend) and tests | n/a | Done (Day 10) |
| 7 | `frontend/index.html` (web dashboard) | n/a | Done (Day 11), improved (Day 13) |
| 8 | `ai_summary.py` | T8, T9 | Planned |
| 9 | `charts.py`, 7-day trend and final report template | T11 | Planned |
| 10 | PDF export | T12 | Planned |

**What works today:** the collector, analyzer and report generator are connected by `main.py`. Each run is also saved in SQLite (`data/dba_pulse.db`), a FastAPI backend lets you list, create, update and delete runs, and a web dashboard shows and manages the runs in the browser. All 38 automated tests pass, and the 20 functional test cases (`day12_checks.py`) pass 20 of 20. A fresh clone was installed and tested on Day 14 using the steps in "Setup" below.

**Not built yet:** AI summary, charts and 7-day trend, PDF export, daily scheduling.

## Architecture

![DBA-Pulse architecture](docs/architecture.png)

Green = implemented, grey dashed = planned.

```mermaid
flowchart LR
    CSV["data/*.csv (sample data)"] --> COL[collector.py]
    COL --> ANA[analyzer.py]
    CFG[config.yaml] --> ANA
    ANA --> DB[("SQLite: database.py")]
    ANA --> REP[report_generator.py]
    REP --> HTML["HTML report"]
    DB <--> API["FastAPI: api.py"]
    UI["Dashboard: frontend/index.html"] <--> API
    MAIN["main.py"] -.runs.-> COL
    ANA -.-> AI["ai_summary.py (Gemini)"]
    DB -.-> CH["charts.py (7-day trend)"]
    AI -.-> REP
    CH -.-> REP
    REP -.-> PDF["PDF export"]
    classDef done fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef planned fill:#f3f4f6,stroke:#9ca3af,color:#374151,stroke-dasharray: 5 5
    class CSV,COL,ANA,CFG,DB,REP,HTML,API,UI,MAIN done
    class AI,CH,PDF planned
```

`main.py` calls each module in order. Each step saves its result as a JSON file that the next step reads, and the analysis is also stored in SQLite. The FastAPI backend reads and writes the same database through `database.py`, and the dashboard talks to the backend with `fetch()`. Only `ai_summary.py` will talk to the internet, and if the AI call fails a fallback text will be used so the report is still produced.

## Requirements and Planning

Full requirements, feature and module breakdown, priorities and task list: [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md)

| Priority | Features |
|----------|----------|
| Must Have | Collector, rules + config, AI summary (with fallback), HTML report, main.py pipeline |
| Should Have | History and 7-day trend, storage chart, PDF export, tests, daily scheduling |
| Could Have | Email or Telegram alerts, live Oracle connection, web page for past reports |

## Modules

| Module | File | Responsibility |
|--------|------|----------------|
| Orchestrator | `main.py` | Runs the pipeline in order and reports errors clearly |
| Collector | `src/collector.py` | Reads the four data tables and cleans them |
| Analyzer (risk rules) | `src/analyzer.py` | Finds the risks in the collected data, gives each a severity, saves `data/analysis.json` |
| Report generator | `src/report_generator.py` | Reads `data/analysis.json`, validates it and builds `data/report.html` with a status, severity cards and a sorted findings table |
| Database | `src/database.py` | Stores each analysis run and its findings in SQLite (create, read, update, delete) |
| API | `src/api.py` | FastAPI backend: REST endpoints for runs and findings, input validation and error codes |
| Dashboard | `frontend/index.html` | Web page that lists runs, shows findings, creates and deletes runs |
| AI summary | `src/ai_summary.py` | Calls the Gemini API for a short summary, with fallback text (planned) |
| Chart generator | `src/charts.py` | Draws the storage chart and the 7-day trend with matplotlib (planned) |

## Folder structure

```
dba-pulse/
├── config/
│   └── config.yaml          thresholds for the rules
├── data/                    sample CSV files (generated outputs are ignored by Git)
├── docs/
│   ├── REQUIREMENTS.md      requirements, modules and task list
│   ├── PROGRESS_REPORT.md   Day 14 progress report
│   ├── ROADMAP.md           December roadmap
│   ├── architecture.png     architecture diagram
│   ├── database.md          database schema and operations
│   ├── api.md               API endpoints
│   ├── collector-notes.md   notes on the collector
│   ├── testing/             Day 12 test report and results
│   ├── day13/               Day 13 before/after screenshots
│   └── screenshots/         Day 14 application screenshots
├── frontend/
│   └── index.html           web dashboard
├── output/                  folder for generated files
├── scripts/
│   ├── make_sample_data.py  creates the sample data
│   ├── db_demo.py           CRUD demonstration
│   └── setup_day3.ps1       project setup script (Day 3)
├── src/
│   ├── collector.py
│   ├── analyzer.py
│   ├── report_generator.py
│   ├── database.py
│   ├── api.py
│   ├── ai_summary.py        planned
│   └── charts.py            planned
├── templates/
│   └── report.html.j2
├── tests/
│   ├── test_collector.py
│   ├── test_analyzer.py
│   ├── test_pipeline.py
│   ├── test_report_generator.py
│   ├── test_database.py
│   └── test_api.py
├── .env.example
├── .gitignore
├── day12_checks.py          20 functional test cases against the live API
├── main.py
├── README.md
└── requirements.txt
```

## Setup

Tested on Windows with Python 3.14.

```powershell
git clone https://github.com/Rafiullah-Niazi/dba-pulse.git
cd dba-pulse
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/make_sample_data.py
```

Run the commands from the project root. To use the AI summary later, copy `.env.example` to `.env` and add your own Gemini API key. The `.env` file is ignored by Git and must never be uploaded.

## How to run

1. Activate the virtual environment:
   ```
   venv\Scripts\activate
   ```
2. Run the full pipeline (collector, analyzer, database, report):
   ```
   python main.py
   ```
3. Open `data/report.html` in your browser to see the report.
4. Run only the report generator (after the analyzer has run):
   ```
   python src/report_generator.py
   ```
5. Start the backend and the dashboard:
   ```
   python -m uvicorn src.api:app --reload
   ```
   Then open `http://127.0.0.1:8000/app/` (dashboard) or `http://127.0.0.1:8000/docs` (Swagger).
6. Run the tests:
   ```
   python -m unittest discover -s tests -p "test_*.py" -v
   ```
7. Run the 20 functional test cases (the server must be running):
   ```
   python day12_checks.py
   ```

## Database

DBA-Pulse stores each analysis run in SQLite (`data/dba_pulse.db`) using
`src/database.py` (tables: `runs`, `findings`; full CRUD). The database is
filled automatically by `python main.py`. An index on `findings(run_id)`
keeps lookups fast.

- Schema and operations: [docs/database.md](docs/database.md)
- Demo of Create/Read/Update/Delete: `python scripts/db_demo.py`
- Tests: `python -m unittest discover -s tests -p "test_*.py" -v`

## API

The backend is built with FastAPI and uses `database.py` for all data access.

Start the backend:

```
python -m uvicorn src.api:app --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive Swagger page.

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/` | Health check |
| GET | `/runs` | List latest runs |
| GET | `/runs/{id}` | Get one run |
| GET | `/runs/{id}/findings` | Findings of one run |
| POST | `/runs` | Create a run with findings |
| PUT | `/runs/{id}/status` | Update overall status |
| DELETE | `/runs/{id}` | Delete a run and its findings |
| GET | `/report` | Latest HTML report |

Full details, examples and error codes: [docs/api.md](docs/api.md)

## Dashboard

The dashboard (`frontend/index.html`) is served by FastAPI at `http://127.0.0.1:8000/app/`. It lists the runs, shows the findings of a run, creates new runs and deletes runs, with loading, empty and error messages.

## Day 13: UI/UX improvements and optimization

The dashboard was improved without changing the project requirements or the API.

**UI/UX**
- Header with navigation, consistent colours and spacing, content in cards
- Coloured status and severity badges (OK/LOW green, WARNING/MEDIUM orange, CRITICAL/HIGH red)
- Responsive layout: tables scroll inside their card on small screens, and the form and buttons adapt on mobile
- Clearer buttons ("View findings", "Delete run", "Save run"), a red style for delete and a message box that stays visible

**Optimization and quality**
- Findings are cached in the browser, so a second "View findings" click sends no request
- Deleting a run removes its row without reloading the table
- Index `idx_findings_run_id` on `findings(run_id)` in `src/database.py`
- BUG-1 fixed: a message with only spaces is rejected with 422 (new unit test added)

**Testing:** 38 automated tests pass, and the 20 functional test cases pass 20 of 20.

### Before and after screenshots

| Screen | Before | After |
|--------|--------|-------|
| Desktop | ![before desktop](docs/day13/before-desktop.png) | ![after desktop](docs/day13/after-desktop.png) |
| Laptop | ![before laptop](docs/day13/before-laptop.png) | ![after laptop](docs/day13/after-laptop.png) |
| Tablet | ![before tablet](docs/day13/before-tablet.png) | ![after tablet](docs/day13/after-tablet.png) |
| Mobile | ![before mobile](docs/day13/before-mobile.png) | ![after mobile](docs/day13/after-mobile.png) |
| Mobile form | ![before mobile form](docs/day13/before-mobile-form.png) | ![after mobile form](docs/day13/after-mobile-form.png) |

Test evidence: `docs/day13/tests-38-ok.png`

## Progress log

- Day 5: Data Collector done
- Day 6: Analyzer done and connected to the collector through `main.py`
- Day 8: Report Generator done (HTML report) and connected to the pipeline
- Day 9: SQLite database layer added (`database.py`, CRUD, tests)
- Day 10: FastAPI backend added (`api.py`, 8 endpoints, 7 API tests)
- Day 11: Web dashboard added and connected to the backend (`frontend/index.html`)
- Day 12: 20 functional test cases run (19 passed, 1 bug found: whitespace-only message)
- Day 13: BUG-1 fixed (20 of 20), dashboard UI/UX and responsive improvements, database index, 38 tests pass
- Day 14: Monthly review: repository cleanup, fresh-clone install check, progress report, updated architecture diagram and December roadmap
- Next: AI summary with the Gemini API

## Tools

Python 3.14, SQLite, FastAPI, Uvicorn, Pydantic, HTML/CSS/JavaScript, unittest and Git/GitHub. Planned: Gemini API (free tier), matplotlib and ReportLab. Everything used in this project is free.

## Author

Rafiullah Niazi, Kabul, Afghanistan
