# Retrieval log

1. `websearch.web_search`: "Supreme Court Trump Carroll certiorari $5 million verdict petition denied OR relisted 25-573" — returned reports that cert was denied in No. 25-573 (the separate $5M verdict) on June 29, 2026 and rehearing denied August 17, 2026, no noted dissents. A different docket from this cell's; used as pre-snapshot context.
2. `websearch.web_search`: "Trump v. Carroll 26-141 Supreme Court petition $83 million presidential immunity Westfall Act Solicitor General relist" — returned the amicus brief PDF link, news summaries of the two petitions, and a tracker page showing 26-141 as pending. No disposition claim and no forecast of this case surfaced.
3. `uv run fedcourts query --court scotus --disposition granted --era roberts --limit 5` — usage error (flag not accepted); no rows.
4. `uv run fedcourts query --docket-number 25-573` — usage error; no rows.
5. `uv run fedcourts query --court scotus --disposition granted --limit 5` — five granted priors (generic); `ranged corpus reads: 39 GET(s), 10158080 byte(s)`.
6. `uv run fedcourts query --court scotus --docket-number 25-573` — one row, Donald J. Trump v. E. Jean Carroll (case_id scotus/73279019); `ranged corpus reads: 18 GET(s), 4718592 byte(s)`. I read only the caption and counsel fields.
7. `metrics/statpack.md` — relist-count, CVSG, amicus-count cuts and the salience band table caption.

No CourtListener MCP calls.
