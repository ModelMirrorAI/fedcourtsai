# Retrieval Log

Mode: `forward` (`record/context.json`, `snapshot_date: 2026-12-09`). In accordance with the prediction rules, no query targeted this case's post-snapshot disposition, subsequent history, or any external forecast of this case.

## 1. `fedcourts` CLI Calls

1. `uv run fedcourts paths --court "scotus" --docket "73281057" --event "evt-brief-sg-disposition" --role predictor && uv run fedcourts query --help`
   - Stderr / ranged reads: none (resolved local predictor paths and displayed `fedcourts query` CLI flags).
2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - `ranged corpus reads: 38 GET(s), 9764864 byte(s)`
   - Returned 10 recent 2020s SCOTUS granted priors, including post-CVSG grant *Robinhood Markets, Inc., et al. v. Vinod Sodha, et al.* (`scotus/9025000944`, No. 25-944, `cvsg_date: 2026-06-01`, `distribution_count: 3`, `date_cert_granted: 2026-11-13`).
3. `uv run fedcourts query --court scotus --citation "585 U.S. 755"`
   - `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned 0 rows (`note: citations filter: only 195 row(s) in scope (scotus) carry any reporter citation at all...`).
4. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`
   - `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from local/cached corpus pages)
   - Returned 5 recent 2020s SCOTUS denied rows, including post-CVSG denial *The GEO Group, Inc. v. Ugochukwu Nwauzor, et al.* (`scotus/73279966`, No. 25-828, `cvsg_date: 2026-05-18`, `distribution_count: 4`, `date_cert_denied: 2026-12-07`).
5. `uv run fedcourts query --court scotus --attorney "D. John Sauer" --disposition granted --limit 10 && uv run fedcourts query --court scotus --attorney "D. John Sauer" --disposition denied --limit 10`
   - Failed with CLI usage error (`Exit Code: 2`, `No such option: --attorney`); no corpus reads executed.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="ca2", case_name="DoorDash v. City of New York", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "docketNumber", "snippet"], num_results=5)`
   - Returned 1 result: *DoorDash, Inc. v. City of New York*, No. 25-81 (2d Cir. Aug. 5, 2026), `cluster_id=10940028`, `opinion_id=11407610` (cited at page 20 of the Solicitor General's invited brief).
2. `mcp_courtlistener_search(type="o", court="ca9", q='"X.AI" "First Amendment" OR "Stolfi"', fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "docketNumber", "snippet"], num_results=5)`
   - Returned 0 results.
3. `mcp_courtlistener_search_document(opinion_id=11407610, query="alternatives", snippet_size=400)`
   - Returned 3 snippets from *DoorDash, Inc. v. City of New York* showing the Second Circuit invalidating NYC's customer-data disclosure mandate under commercial-speech intermediate scrutiny for failure to show the design served city interests better than less burdensome alternatives.
4. `mcp_courtlistener_search(type="o", q='"Pharmaceutical Research" AND "Stolfi"', fields=["caseName", "court_id", "dateFiled", "docketNumber", "opinions"], num_results=10)`
   - Returned 3 results: the Ninth Circuit decision below (*Pharmaceutical Research and Manufacturers of America v. Stolfi*, No. 24-1570, filed Aug. 26, 2025), a district-court decision, and *United States of America Chamber of Commerce v. Sanchez*, No. 25-5327 (9th Cir. Nov. 9, 2026), `opinion_id=11525577`.
5. `mcp_courtlistener_search_document(opinion_id=11525577, query="Stolfi", snippet_size=450)`
   - Returned error: `"No text is available for this document."`
6. `mcp_courtlistener_search(type="o", court="ca9", docket_number="25-5327", q="Stolfi", fields=["caseName", "cluster_id", "dateFiled", "opinions", "panel_names"], num_results=5)`
   - Returned 1 result (*United States of America Chamber of Commerce v. Sanchez*, `cluster_id=11057787`, `dateFiled="2026-11-09"`) with caption snippet.

## 3. Open-Web Searches (`websearch` MCP Server)

1. `mcp_websearch_web_search(query='"Chamber of Commerce v. Sanchez" "25-5327" "First Amendment"', max_results=5)`
   - Returned 5 results summarizing the Ninth Circuit's November 9, 2026 divided panel decision in *Chamber of Commerce v. Sanchez*, No. 25-5327, preliminarily enjoining California's SB 261 climate-risk narrative disclosure mandate under strict scrutiny while affirming denial of a preliminary injunction as to SB 253 emissions reporting.
2. `mcp_websearch_web_search(query='"Sanchez" "Stolfi" "SB 261" OR "HB 4005"', max_results=5)`
   - Returned 5 results including excerpts from the Ninth Circuit's November 9, 2026 *Sanchez* slip opinion holding that SB 261 does not regulate commercial speech because it requires predictive judgments about climate financial risks, and citing *Stolfi*, 153 F.4th at 816, on the *Bolger* commercial-speech inquiry.
