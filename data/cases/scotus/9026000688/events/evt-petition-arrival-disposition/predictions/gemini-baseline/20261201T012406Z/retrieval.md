# Retrieval Log — `scotus/9026000688` (`evt-petition-arrival-disposition`)

All lookups beyond the provisioned files in `data/cases/scotus/9026000688/record/` and `event.yaml` are logged below. No lookup queried this case's own Supreme Court disposition, post-cutoff docket history, or external forecasts.

## 1. `fedcourts` CLI Calls

1. **Path & CLI flag check (no corpus read):**
   - `uv run fedcourts paths --court "scotus" --docket "9026000688" --event "evt-petition-arrival-disposition" --role predictor`
   - `uv run fedcourts query --help`
   - Returned cell paths and CLI flag documentation.

2. **Initial `fedcourts query` attempt (failed on unrecognized flag; 0 corpus reads):**
   - `uv run fedcourts query --court scotus --citation "546 U.S. 164" --exclude-case scotus/9026000688 --limit 5`
   - Result: Failed immediately with `No such option: --exclude-case` (since `fedcourts query` excludes open cases by default unless `--include-open` is passed); chained commands did not execute.

3. **Corpus query 1 — parallel citation filter (`546 U.S. 164`):**
   - `uv run fedcourts query --court scotus --citation "546 U.S. 164" --limit 5`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned (`note: citations filter: only 195 row(s) in scope (scotus) carry any reporter citation at all...`).

4. **Corpus query 2 — 2020s granted SCOTUS cert priors:**
   - `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Stderr: `ranged corpus reads: 38 GET(s), 9961472 byte(s)`
   - Result: Returned 10 resolved 2020s granted SCOTUS cert rows (e.g., `scotus/73280982`, *Robinhood Markets, Inc. v. Sodha*, etc.) for counsel/amicus/salience comparison.

5. **Corpus query 3 — 2020s denied SCOTUS cert priors:**
   - `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Executed in the same shell invocation immediately after Query 2; output past 41 KB was truncated in tool display after returning 10 resolved 2020s denied SCOTUS cert rows.

## 2. CourtListener MCP Lookups (External Precedent & Related Prior Litigation Only)

1. `mcp_courtlistener_search(type="r", case_name="Innovation Ventures v. U.S. Wholesale Outlet", num_results=10, fields=["caseName", "court_id", "docketNumber", "dateFiled", "docket_id", "absolute_url"])`
   - Returned 3 RECAP dockets (`ca9` No. 25-3460, `ca9` No. 21-55397, `cacd` No. 2:18-cv-01077) for the earlier Ninth Circuit Robinson-Patman case (*Innovation Ventures*) relied upon by the panel below.
2. `mcp_courtlistener_search(type="o", citation="89 F.4th 1126", num_results=5, fields=["caseName", "court_id", "dateFiled", "citation", "cluster_id", "opinions", "absolute_url"])`
   - Returned 1 cluster (`cluster_id: 9414811`): *U.S. Wholesale Outlet & Distr. v. Innovation Ventures, LLC*, 89 F.4th 1126 (9th Cir. July 20, 2023).
3. `mcp_courtlistener_search(type="o", citation="799 F.3d 202", num_results=5, fields=["caseName", "court_id", "dateFiled", "citation", "cluster_id", "opinions", "absolute_url"])`
   - Returned 1 cluster (`cluster_id: 8442377`, `opinion_id: 8413630`): *Cash & Henderson Drugs, Inc. v. Johnson & Johnson, Caremark L.L.C.*, 799 F.3d 202 (2d Cir. Aug. 27, 2015), the principal Second Circuit split authority cited by the petition and dissental.
4. `mcp_courtlistener_search(type="o", court="scotus", q='"Innovation Ventures" OR "Cash & Henderson" OR "Robinson-Patman"', num_results=10, fields=["caseName", "dateFiled", "citation", "docketNumber", "absolute_url"])`
   - Returned 82 historical SCOTUS opinions mentioning Robinson-Patman (top hits: *Volvo Trucks*, 546 U.S. 164 (2006); *Credit Suisse*, 551 U.S. 264 (2007); *Weyerhaeuser*, 549 U.S. 312 (2007); *Brooke Group*, 509 U.S. 209 (1993); *Texaco v. Hasbrouck*, 496 U.S. 543 (1990)).
5. `mcp_courtlistener_search_document(opinion_id=8413630, query="de minimis", snippet_size=500)`
   - Returned 12 snippets from *Cash & Henderson*, 799 F.3d 202, confirming its summary-judgment posture (~1% *de minimis* lost customers rebutting the *Morton Salt* inference).
6. `mcp_courtlistener_search_document(opinion_id=8413630, query="substantial", snippet_size=500)`
   - Returned 20 of 22 snippets from *Cash & Henderson*, 799 F.3d 202, verifying its Section 2(a) "potential for substantial harm to competition" discussion.
7. `mcp_courtlistener_search(type="d", court="scotus", q='"Innovation Ventures"', num_results=5, fields=["caseName", "docketNumber", "dateFiled", "docket_id"])`
   - Returned 0 results.
8. `mcp_courtlistener_search(type="o", court="scotus", q='"Innovation Ventures" OR "Cash & Henderson" OR "Robinson-Patman"', order_by="dateFiled desc", num_results=10, fields=["caseName", "dateFiled", "citation", "docketNumber"])`
   - Returned 82 results sorted newest-first; confirmed no SCOTUS Robinson-Patman merits opinion since *Volvo Trucks* (2006) (`Credit Suisse` and `Weyerhaeuser` in 2007 merely mention the RPA in passing) and no published dissent from cert denial in *Cash & Henderson* or *Innovation Ventures*.
9. `mcp_courtlistener_search(type="o", court="scotus", q='"Wholesale Outlet"', num_results=5, fields=["caseName", "dateFiled", "citation", "docketNumber"])`
   - Returned 2 older unrelated SCOTUS opinions (*City of Lafayette* (1978); *Bausch & Lomb* (1944)).
10. `mcp_courtlistener_search(type="o", citation="546 U.S. 164", num_results=3, fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"])`
    - Returned 147 citation-token matches from February 2006 (`546 U.S.`).

## 3. Web Searches

None attempted.
