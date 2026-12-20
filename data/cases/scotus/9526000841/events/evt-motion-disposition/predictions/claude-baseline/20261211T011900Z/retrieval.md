# Retrieval log

Beyond the provisioned inputs (snapshot, context.json, application.txt, documents.json) and the committed `metrics/statpack.md` (interim-docket section and applicant-class table):

1. `uv run fedcourts paths --court scotus --docket 9526000841 --event evt-motion-disposition --role predictor` — resolved paths.
2. `uv run fedcourts query --help` — read the filter surface.
3. `uv run fedcourts query --court scotus --docket-number 24A1059` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Returned Noem v. National TPS Alliance, substantive application, disposition granted 2025-05-19, 4 amicus filings.
4. `uv run fedcourts query --court scotus --docket-number 25A326` — `ranged corpus reads: 1 GET(s), 262144 byte(s)`. Returned the second application, granted 2025-10-03, 4 amicus filings.
5. `uv run fedcourts query --court scotus --docket-number 26A714` — `ranged corpus reads: 1 GET(s), 262144 byte(s)`. Returned the November 2026 application in this litigation, withdrawn 2026-11-19, no response/referral/amicus.
6. `websearch.web_search`: "Ninth Circuit National TPS Alliance v. Mullin Venezuela TPS December 2026 affirms vacatur Supreme Court stay application" — 5 results: two litigation-tracker pages (status through early Dec 2026: GVR on Oct 5, 26A714 filed Nov 18 and withdrawn Nov 19), a LinkedIn post on 26A714, a Justia summary of the Ninth Circuit's Dec 8, 2026 opinion (vacatur reviewable notwithstanding Doe; affirmed), and the SG's 26A714 withdrawal letter. None claimed a disposition of 26A841 and none carried a forecast.

No CourtListener MCP calls were made.
