# Retrieval log

- `uv run fedcourts query --help` (twice, to read the filter surface).
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (unknown era token); printed the interface help.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — returned 5 recent granted rows (Abrams v. United States; Robinhood Markets; two Mullin v. ... DHS dockets; Goldman Sachs Bank USA v. Brown). stderr: `ranged corpus reads: 39 GET(s), 10223616 byte(s)`. Not informative for this case.
- `metrics/statpack.md` — salience band table, relist-count, CVSG and amicus-count cuts.
- `websearch.web_search`: "Solicitor General brief federal respondents support certiorari Kentucky v. EPA PM2.5 NAAQS D.C. Circuit 26-277" — returned snippets of the Brief for the Federal Respondents in Support of Petitioners (justice.gov, 4cleanair.org, uschamber.com copies) and of the Kentucky reply brief (nam.org). Used only to confirm that the federal respondents support the petitions; no forecast of the case surfaced, and nothing claimed a disposition.
- No CourtListener MCP lookups.
