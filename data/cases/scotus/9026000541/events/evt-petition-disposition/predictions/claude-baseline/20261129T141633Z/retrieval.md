# Retrieval log

Corpus (via `uv run fedcourts`):
- `uv run fedcourts paths --court scotus --docket 9026000541 --event evt-petition-disposition --role predictor` — resolved paths.
- `uv run fedcourts query --help` — read the filter surface.
- `uv run fedcourts query --court scotus --docket-number 25-238` — stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Row: Khaya (formerly Viramontes) v. Cook County, granted, `date_cert_granted` 2026-06-30, 22 distributions, merits brief filed 2026-10-21, undecided. (Run a second time to print the row without attorney lists; I did not record that run's stderr line.)
- `uv run fedcourts query --court scotus --docket-number 25-566` — stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`. Row: Grant v. Higgins, granted 2026-06-30, 17 distributions, undecided.
- `uv run fedcourts query --court scotus --disposition gvr --era roberts` — refused: usage error (`roberts` is not an era token); not re-issued.
- `metrics/statpack.md` — salience-band table (sal-v9), relist-count and CVSG cuts for the paid scored segment.

Web searches:
- "Supreme Court grants certiorari Viramontes v. Cook County Grant v. Higgins AR-15 assault weapons ban argument" — confirmed the June 30, 2026 grant and consolidation (Duke firearms-law blog, Jurist, SCOTUSblog case page, the joint appendix on supremecourt.gov).
- "Viramontes v. Cook County oral argument justices AR-15 ban argument recap" — argument is set for Dec 2, 2026 and has not happened; Cook County filed a suggestion of mootness on Nov 5, 2026 in No. 25-238 (SCOTUSblog, Bloomberg Law, supremecourt.gov filing listing).

CourtListener MCP: not used. No page fetched. No forecast of this case surfaced.
