# Retrieval Log

## Corpus Lookups (`uv run fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "73281057" --event "evt-petition-disposition" --role predictor && uv run fedcourts query --help`
   - Resolved cell paths (`case_id: scotus/73281057`) and reviewed `fedcourts query` CLI flags. No corpus read transfer.
2. `uv run fedcourts query --court scotus --stage cert --case-type paid --cvsg --resolved-only --limit 50`
   - Rejected by CLI option parser (`No such option: --stage`), printing the full `fedcourts query` option list. No corpus read transfer.
3. `uv run fedcourts query --court scotus --stage cert --case-type paid --band high --qp "First Amendment" --resolved-only --limit 30`
   - Rejected by CLI option parser (`No such option: --stage`), run in parallel with #2. No corpus read transfer.
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 25`
   - `ranged corpus reads: 13 GET(s), 3407872 byte(s)`
   - Returned 25 recent 2020s SCOTUS cert grants, including *Robinhood Markets, Inc. v. Sodha* (No. 25-944, `scotus/73280982`, CA9 CVSG petition granted 2026-11-13 at `distribution_count = 3`).
5. `uv run fedcourts query --court scotus --disposition granted-in-part --era 2020s --limit 20`
   - `ranged corpus reads: 1160 GET(s), 303693824 byte(s)`
   - Returned 0 SCOTUS cert rows, confirming partial/limited-QP cert grants resolve under `granted` rather than `granted-in-part`.
6. `uv run fedcourts query --court scotus --judge "Lucy H. Koh" --judge "Carlos T. Bea" --limit 15`
   - `ranged corpus reads: 749 GET(s), 196149248 byte(s)`
   - Returned 0 SCOTUS rows (lower-court panel judges not populated on SCOTUS corpus rows).
7. `uv run fedcourts query --court scotus --merits-judgment any --case-name "Becerra" --limit 10`
   - `ranged corpus reads: 113 GET(s), 29622272 byte(s)`
   - Returned recent merits-decided *Becerra* captions (e.g., *Becerra v. San Carlos Apache Tribe*, No. 23-250).
8. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 60`
   - `ranged corpus reads: 29 GET(s), 7602176 byte(s)`
   - Returned 60 recent 2020s SCOTUS cert grants, including 4 post-CVSG grants (`25-944` *Robinhood Markets v. Sodha*, `distribution_count = 3`; `24-1016` *RiseandShine Corp. v. PepsiCo*, `distribution_count = 3`; `25-159` *Hoffmann v. WBI Energy Transmission*, `distribution_count = 4`; `25-183` *Crowther v. Board of Regents*, `distribution_count = 4`).
9. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 25`
   - `ranged corpus reads: 30 GET(s), 7667712 byte(s)`
   - Returned 25 recent 2020s SCOTUS GVRs, including 1 post-CVSG GVR (`25-442` *Roybal v. Griffith*, `distribution_count = 3`).

## CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `citation="185 F.4th 1"`)
   - Returned 0 results (recent 2026 `F.4th` reporter citation not yet indexed by citation string).
2. `mcp_courtlistener_search` (`type="o"`, `citation="196 F.4th 457"`)
   - Returned 0 results (recent 2026 `F.4th` reporter citation not yet indexed by citation string).
3. `mcp_courtlistener_search` (`type="o"`, `court="ca2"`, `case_name="DoorDash"`, `filed_after="2025-01-01"`)
   - Returned 1 hit: *DoorDash, Inc. v. City of New York*, No. 25-81 (2d Cir. Aug. 5, 2026), `cluster_id: 10940028`.
4. `mcp_courtlistener_search` (`type="o"`, `court="ca9"`, `case_name="Chamber of Commerce"`, `filed_after="2025-08-01"`)
   - Returned 2 hits: *United States of America Chamber of Commerce v. Sanchez*, No. 25-5327 (9th Cir. Nov. 9, 2026), `cluster_id: 11057787`; and *California Chamber of Commerce v. Bonta*, No. 25-6874 (9th Cir. Oct. 29, 2026), `cluster_id: 11049399`.
5. `mcp_courtlistener_search` (`type="d"`, `court="scotus"`, `party_name="Chamber of Commerce"`, `filed_after="2026-06-01"`)
   - Returned 21 SCOTUS dockets; confirmed no cert petition in *U.S. Chamber of Commerce v. Sanchez* had been docketed yet as of late December 2026.
6. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10940028`)
   - Retrieved cluster metadata for *DoorDash, Inc. v. City of New York*, linking to `opinions/11407610/`.
7. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=11057787`)
   - Retrieved cluster metadata for *U.S. Chamber of Commerce v. Sanchez*, linking to `opinions/11525577/`.
8. `mcp_courtlistener_search_document` (`opinion_id=11407610`, `query="Central Hudson"`, `snippet_size=400`)
   - Returned 17 snippets from *DoorDash, Inc. v. City of New York*, verifying that the Second Circuit rejected *Zauderer* review, applied *Central Hudson* intermediate scrutiny, and affirmed judgment invalidating New York City's compelled disclosure ordinance.
9. `mcp_courtlistener_search_document` (`opinion_id=11525577`, `query="Stolfi"`, `snippet_size=450`)
   - Returned `"No text is available for this document."`
10. `mcp_courtlistener_search_document` (`opinion_id=11525577`, `query="Zauderer"`, `snippet_size=400`)
    - Returned `"No text is available for this document."`
11. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=11049399`)
    - Retrieved cluster metadata for *California Chamber of Commerce v. Bonta*, linking to `opinions/11517181/`.
12. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `query={"docket": 73280982, "fields": ["date_filed", "description"]}`)
    - Returned 0 results (SCOTUS docket entries are not stored in RECAP `docket-entries`).
13. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `query={"docket": 73274853, "fields": ["date_filed", "description"]}`)
    - Returned 0 results (SCOTUS docket entries are not stored in RECAP `docket-entries`).

## Web Searches (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search` (`query=""CVSG" "Solicitor General" recommends grant rate certiorari Supreme Court"`, `max_results=5`)
   - Returned 5 general legal/empirical sources on historical Supreme Court CVSG grant rates (~34% overall) and SG recommendation agreement rates (~80%+ overall, with higher agreement on SG grant recommendations alongside occasional partial-grant denials such as *American Axle*). No material or forecast concerning No. 25-1018 surfaced.
2. `mcp_websearch_web_search` (`query=""Solicitor General" "CVSG" empirical "recommends grant" OR "recommended granting" certiorari rate"`, `max_results=5`)
   - Returned 5 general empirical sources (including Empirical SCOTUS data on the ~22% grant-recommendation vs. ~78% denial-recommendation split in OSG CVSG briefs). No material or forecast concerning No. 25-1018 surfaced.
