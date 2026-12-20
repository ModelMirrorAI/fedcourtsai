# Retrieval log

- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — rejected (unknown era token); printed the interface help.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — 5 recent granted priors returned (e.g. Abrams v. United States; Robinhood Markets v. Sodha); `ranged corpus reads: 39 GET(s), 10223616 byte(s)`. Not decisive.
- `uv run fedcourts query --docket-number 26-298 --include-open` — returned a usage error; not retried (the companion docket is provisioned under `record/related/`).
- `metrics/statpack.md` — relist, CVSG, amicus-count and salience-band tables.
- `websearch.web_search`: "Kentucky v. EPA PM2.5 NAAQS certiorari Solicitor General brief federal respondents support D.C. Circuit thorough review" — 5 results (Harvard EELP tracker timeline, Justia summary of the D.C. Circuit opinion, the Kentucky AG's copy of the petition, two others). Background only; no disposition and no forecast of this petition surfaced.
- No CourtListener MCP calls.
