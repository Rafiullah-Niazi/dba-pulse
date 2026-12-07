# Day 12 - Testing Report (DBA-Pulse)

Run date: 2026-12-07 08:38  
Repo: https://github.com/Rafiullah-Niazi/dba-pulse

**Executed:** 20 | **Pass:** 20 | **Fail:** 0

| ID | Module | Scenario | Input | Expected | Actual | Status |
|---|---|---|---|---|---|---|
| TC-01 | API | List runs | GET /runs?limit=20 | 200 and a list of runs | HTTP 200, list=True | Pass |
| TC-02 | API | Create valid run | status OK, finding Tablespace/LOW/'Day12 test' | 200/201 and a run_id | HTTP 201, run_id=32 | Pass |
| TC-03 | Database | Created data is stored and returned | GET /runs/32/findings | 200 and the same finding text | HTTP 200, text found=True | Pass |
| TC-04 | API | Invalid overall_status | overall_status='BAD' | 422 | HTTP 422 | Pass |
| TC-05 | API | Invalid severity | severity='URGENT' | 422 | HTTP 422 | Pass |
| TC-06 | API | Empty message | message='' | 400 or 422 (rejected) | HTTP 422 | Pass |
| TC-07 | API | Whitespace-only message | message='   ' | 400 or 422 (rejected) | HTTP 422 | Pass |
| TC-08 | API | Empty findings list | findings=[] | No server error (accepted or clean 4xx) | HTTP 201 | Pass |
| TC-09 | API | Missing findings field | body without findings | No server error (accepted or 422) | HTTP 201 | Pass |
| TC-10 | API | Findings of a missing run | GET /runs/999999/findings | 404 | HTTP 404 | Pass |
| TC-11 | API | Delete a missing run | DELETE /runs/999999 | 404 | HTTP 404 | Pass |
| TC-12 | API | Non-numeric limit | GET /runs?limit=abc | 422 | HTTP 422 | Pass |
| TC-13 | API | Limit = 0 | GET /runs?limit=0 | No server error (200 or 422) | HTTP 400 | Pass |
| TC-14 | API | Negative limit | GET /runs?limit=-5 | No server error (200 or 422) | HTTP 400 | Pass |
| TC-15 | API/Security | HTML text in message | <b>hi</b><script>alert(1)</script> | Stored and returned as plain text (page escapes it with esc()) | HTTP 201, round-trip=True | Pass |
| TC-16 | API | Very long message (2000 chars) | message = 2000 x 'x' | No server error | HTTP 201 | Pass |
| TC-17 | Database | Delete removes run | DELETE /runs/37, then GET findings | Delete 200/204, then findings return 404 | DELETE HTTP 200, GET HTTP 404 | Pass |
| TC-18 | API | Malformed JSON body | {not json | 422 (or 400) | HTTP 422 | Pass |
| TC-19 | Frontend | Dashboard is served | GET /app/ | 200 and the dashboard HTML | HTTP 200, 'DBA-Pulse' in page=True | Pass |
| TC-20 | Regression | Full automated test suite | python -m unittest discover -s tests | All tests OK | Ran 76 tests, OK | Pass |

## Bugs identified

- None

## Pending issues

- UI behaviours (View, Delete with confirmation, empty-field validation, backend-stopped message, double-click) are implemented but were not re-executed in this run; they need manual re-test.
- No automated browser (UI) tests; the frontend is tested manually only.