# Retrieval Log — `scotus/9026000584` (`evt-order-call-for-response-disposition`)

Mode: `forward` (`cutoff: 2026-12-02`, `run_id: 20261205T010909Z`).

## 1. Corpus CLI Queries (`uv run fedcourts query`)

1. `uv run fedcourts query --court scotus --citation "576 U.S. 200" --limit 5`
   - Transfer: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned: 0 rows (CLI noted that only 195 SCOTUS rows in scope populate own parallel reporter citations).
2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer: `ranged corpus reads: 38 GET(s), 9830400 byte(s)`
   - Returned: 10 recent OT2025/OT2026 granted SCOTUS cert priors (e.g., *James P. Abrams v. United States*, No. 25-1236, granted Dec. 4, 2026 at `distribution_count = 3`, originating from `ca3`), confirming multi-distribution patterns prior to plenary grants.
3. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10` (and compact formatting re-read at `--limit 5`)
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from cached pages fetched by prior call)
   - Returned: recent 2020s SCOTUS denied dockets (`26A785`, `26-6246`, `26A753`, `26A762`, `26A776`).

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="r", court="ca7", case_name="Nichols v. Boardman", fields=["caseName", "docketNumber", "dateFiled", "docket_id", "status"])`
   - Returned: Error — `Rate limit exceeded: HTTP 429: {'detail': 'Request was throttled. Rate limit exceeded: 300/hour. Expected available in 1003 seconds.'}`
2. `mcp_courtlistener_search(type="o", court="ca3", case_name="Carroll v. Craddock", fields=["caseName", "docketNumber", "dateFiled", "citation", "cluster_id", "opinions", "status"])`
   - Returned: Error — `Rate limit exceeded: HTTP 429: {'detail': 'Request was throttled. Rate limit exceeded: 300/hour. Expected available in 1003 seconds.'}`
3. `mcp_courtlistener_search(type="o", case_name="Gilliam v. Gerregano", fields=["caseName", "court_id", "docketNumber", "dateFiled", "citation", "cluster_id", "opinions", "status"])`
   - Returned: Error — `Rate limit exceeded: HTTP 429: {'detail': 'Request was throttled. Rate limit exceeded: 300/hour. Expected available in 1003 seconds.'}`

## 3. Official Docket & Related-Litigation Web Lookups (`forward` mode)

1. `web_fetch` on `https://www.supremecourt.gov/docket/docketfiles/html/public/26-584.html` and `https://www.supremecourt.gov/docket/docketfiles/html/public/25-107.html`
   - Returned: Docket metadata for `26-584` (*Jack v. Whateley*) and full proceedings history for `25-107` (*Gilliam v. Gerregano*, from the Supreme Court of Tennessee, decided Feb. 26, 2025: 4 amicus briefs filed Aug. 2025; respondent waived Aug. 27, 2025; distributed Sept. 3, 2025; Response Requested Sept. 5, 2025; extended and redistributed Nov. 19, 2025 for Dec. 5, 2025 Conference; certiorari denied Dec. 8, 2025).
2. `web_fetch` on `https://www.supremecourt.gov/RSS/Cases/JSON/26-584.json`
   - Returned: Full live JSON `ProceedingsandOrder` list for `26-584`, confirming the docket remains pending with identical entries to provisioned snapshot `2026-12-02.json` (most recent entry: `Dec 01 2026: Response Requested. (Due December 31, 2026)`) and zero amicus filings through December 5, 2026.
3. `web_fetch` on `https://www.supremecourt.gov/RSS/Cases/JSON/25-107.json`
   - Returned: Tool reported inability to fetch that JSON URL directly due to browsing restriction.
4. `google_web_search(query='"Nichols" "Boardman" "26-1043" Seventh Circuit personalized license plates')`
   - Returned: Confirmed that *M J Nichols Company, Inc. v. Kristina Boardman*, No. 26-1043 (7th Cir.), appealing W.D. Wis.'s government-speech summary ruling regarding `"RDRRAGE"`, was argued before the Seventh Circuit on September 17, 2026 and remained pending decision.
5. `google_web_search(query='"25-107" "Gilliam v. Gerregano" certiorari denied December 2025')`
   - Returned: Confirmed that certiorari in *Gilliam v. Gerregano*, No. 25-107, was denied on December 8, 2025 without any noted dissent or separate statement.
