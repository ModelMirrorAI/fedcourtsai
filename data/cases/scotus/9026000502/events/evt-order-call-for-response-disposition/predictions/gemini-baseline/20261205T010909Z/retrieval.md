# Retrieval Log

All lookups performed beyond the provisioned files under `data/cases/scotus/9026000502/record/`, `event.yaml`, and committed `metrics/statpack.{md,json}`:

## 1. Corpus CLI (`uv run fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000502" --event "evt-order-call-for-response-disposition" --role predictor`
   - Resolved `case_id` (`scotus/9026000502`), `corpus` (`corpus/corpus.db`), and `event` path.
2. `uv run fedcourts query --help`
   - Inspected structured filter flags before running corpus queries.
3. `uv run fedcourts query --court scotus --docket-number 26-502`
   - Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned the open corpus row for *Rachel Beth Odom v. Oklahoma* (`26-502`, `last_live_polled: "2026-12-05"`, `response_filed_at: null`, `amicus_briefs: null`, `distribution_count: 1`).
4. `uv run fedcourts query --court scotus --docket-number 26A715` (run in initial batch and re-run individually to read untruncated JSON)
   - Batch stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Individual re-run stderr: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Returned the resolved corpus row for linked emergency stay application `26A715` (*Rachel Beth Odom v. Oklahoma*, `disposition: "denied"`, `date_decided: "2026-11-19"`, `response_requested: false`, `referred_to_court: false`, `amicus_briefs: 0`).
5. `uv run fedcourts query --court scotus --citation "425 U.S. 308" --citation "431 U.S. 801" --citation "380 U.S. 545" --citation "455 U.S. 745"` (run in initial batch and re-run with `--limit 5`)
   - Individual re-run stderr: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Returned 0 rows with the CLI note that `--citation` matches a case's own parallel citations across the 195 SCOTUS rows carrying citations rather than a citing-cases graph.
6. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10` and `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 10` (in initial combined shell batch)
   - Executed in the same initial shell batch; output was truncated after Query 2 by CLI output collapsing.
7. Local read-only baseline check on committed `metrics/statpack.json`:
   - `uv run python -c '... summary_route_base_rate(2026, sp, lookback_terms=10) ...'`
   - Returned `0.3475877192982456` (exact paid-segment cert-order disposition baseline for Term 2026).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", q='"Baxter v. Palmigiano" "adverse inference" ("parental" OR "deprived" OR "dependency" OR "custody")', num_results=10)`
   - Returned 246 hits, surfacing *In re Dependency of A.M.F.*, 526 P.3d 32 (Wash. 2023) (`opinion_id: 11809582`), *Baxter v. Palmigiano*, 425 U.S. 308 (1976), *In re Ivory W.*, 342 Conn. 692 (2022) (`opinion_id: 6329027`), and *Brad S. v. State of Alaska, DHSS, OCS* (Alaska Feb. 7, 2025, `opinion_id: 10795869`).
2. `mcp_courtlistener_search(type="o", court=["okla", "oklacivapp"], q='"Odom" OR "123,076" OR "123,788" OR "E.O.D."', num_results=10)`
   - Returned 23 older unrelated Oklahoma cases; confirmed No. 123,076 (unpublished March 9, 2026 COCA memorandum opinion) and No. 123,788 are not published on CourtListener.
3. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2015-01-01", q='"Baxter v. Palmigiano" OR "Lefkowitz v. Cunningham" OR "Armstrong v. Manzo"', num_results=10)`
   - Returned 0 SCOTUS opinions since 2015 citing those three decisions.
4. `mcp_courtlistener_read_document(opinion_id=11809582, chunk_index=[0, 1, 2], chunk_size=8000)`
   - Returned error: `"No text is available for this document."` (*In re Dependency of A.M.F.*, Wash. 2023 stub record).
5. `mcp_courtlistener_search(type="o", q='"456 N.J. Super. 245" OR ("Child Protection" "S.K." "Baxter" "adverse inference")', num_results=5)`
   - Returned 7 hits, headed by *DCPP v. S.K. and C.K.*, 456 N.J. Super. 245, 193 A.3d 309 (N.J. Super. Ct. App. Div. 2018) (`opinion_id: 4430558`).
6. `mcp_courtlistener_search(type="o", court="scotus", q='"Ivory W." OR "A.M.F." OR "Palmigiano"', num_results=10)`
   - Returned 36 historical SCOTUS hits (most recently *McKune v. Lile*, 536 U.S. 24 (2002), and *Mitchell v. United States*, 526 U.S. 314 (1999)); no recent cert opinions on *Ivory W.* or *A.M.F.*.
7. `mcp_courtlistener_search_document(opinion_id=[4430558, 6329027, 10795869], query="adverse inference", snippet_size=400)`
   - Returned matching snippets across *DCPP v. S.K.* (21 matches), *In re Ivory W.* (Conn. 2022), and *Brad S.* (Alaska 2025).
8. `mcp_courtlistener_read_document(opinion_id=4430558, chunk_index=[8, 9], chunk_size=8000)`
   - Read the doctrinal analysis in *DCPP v. S.K.* holding that where a parent faces parallel criminal sexual-abuse charges without use immunity and no non-hearsay corroboration exists, drawing an adverse inference to supply statutory corroboration violates the Fifth Amendment.
9. `mcp_courtlistener_read_document(opinion_id=10795869, chunk_index=[4], chunk_size=8000)` and `mcp_courtlistener_read_document(opinion_id=10795869, chunk_index=[5], chunk_size=8000)`
   - Read *Brad S. v. State of Alaska, DHSS, OCS* (Alaska 2025), upholding an adverse inference from a father's Fifth Amendment invocation alongside pending criminal charges where substantial independent evidence existed.
10. `mcp_courtlistener_search(type="o", q='"526 P.3d 32" OR "Dependency of A.M.F."', num_results=5)`
    - Located the underlying Washington Court of Appeals opinion in *In re Dependency of A.M.F.* (`opinion_id: 11264831`) and subsequent 2026 citations (`opinion_id: 11253318`).
11. `mcp_courtlistener_search_document(opinion_id=11253318, query="A.M.F.", snippet_size=400)` and `mcp_courtlistener_search_document(opinion_id=11264831, query="adverse inference", snippet_size=400)`
    - Located the Fifth Amendment discussion in *In re Dependency of A.M.F.*, 23 Wn. App. 2d 135, 514 P.3d 755 (2022), *aff'd*, 1 Wn.3d 407, 526 P.3d 32 (2023).
12. `mcp_courtlistener_read_document(opinion_id=11264831, chunk_index=[2], chunk_size=8000)`
    - Read *A.M.F.*'s distinction between *Garrity*/*Spevack* (automatic forfeiture from silence alone) and *Baxter* (permissible adverse inference where ample independent evidence supports the dependency/termination finding), and its explicit factual distinction of *DCPP v. S.K.*.

## 3. Live Web Fetch (`forward` mode)

1. `web_fetch` on `https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/26-502.html`
   - Returned a partial ASPX wrapper summary that omitted November/December 2026 entries; relied instead on the authoritative provisioned `2026-12-02.json` snapshot and the live-polled `2026-12-05` corpus row from `fedcourts query`. No external web searches were run, and no forecasts were encountered.
