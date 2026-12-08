# Retrieval Log

Mode: `forward` (`context.json`: `mode = "forward"`, `snapshot_date = "2026-12-07"`, `cutoff = "2026-12-08"`).

## 1. Corpus & CLI Lookups (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000272" --event "evt-order-relist-disposition" --role predictor`
   - Returned case_id `scotus/9026000272`, corpus path, and event path.
2. `uv run fedcourts corpus stats --db corpus/corpus.db --context data/cases/scotus/9026000272/record/context.json`
   - Failed (CLI usage error: no subcommand `corpus`).
3. `uv run fedcourts --help` and `uv run fedcourts query --help && uv run fedcourts stats --help && uv run fedcourts similar-questions --help`
   - Inspected CLI options for corpus retrieval.
4. `uv run fedcourts stats --court scotus --cert-stage --resolved-only --group-by salience_band && uv run fedcourts similar-questions --docket 26-272 --as-of 2026-12-07 --limit 5`
   - `stats` returned `skipped: true` and `similar-questions` exited with code 1 because no local `corpus/corpus.db` file is present on disk (expected in ranged/service cell environments; pre-rendered `metrics/statpack.md`, `metrics/amicus-line.json`, and `record/same-question.json` were read instead).
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5`
   - Transfer stderr/header: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`
   - Returned 5 recent OT 2026 granted priors (`25-1236` *Abrams v. United States*, `25-944` *Robinhood Markets v. Sodha*, `26-239` *Mullin v. RAICES* [SG petition from `cadc` granted at `distribution_count = 2`], `26A560` *Mullin v. Friends of the Ruidosa Church*, and `25-1408` *Goldman Sachs Bank USA v. Brown*).
6. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 5`
   - Transfer stderr/header: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 5 recent OT 2026 GVR priors (`26-5378`, `26-5401`, `26-5444`, `25-1421`, `26-5528`), confirming routine criminal/IFP GVRs at `distribution_count = 1` and paid GVR `25-1421` at `distribution_count = 2`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="d", court="ca9", case_name="Shilling v. United States", fields=["caseName", "docketNumber", "dateFiled", "docket_id"])`
   - Returned 0 results (caption is *Shilling v. Trump*).
2. `mcp_courtlistener_search(type="d", court="dcd", case_name="Talbott v. United States", fields=["caseName", "docketNumber", "dateFiled", "docket_id"])`
   - Returned 9 older unrelated *Talbott* dockets (2011–2015).
3. `mcp_courtlistener_search(type="d", court="dcd", docket_number="25-cv-00240", fields=["caseName", "docketNumber", "dateFiled", "docket_id"])`
   - Returned 1 result: *TALBOTT v. TRUMP*, No. `1:25-cv-00240`, `docket_id = 69583866`.
4. `mcp_courtlistener_search(type="d", court="ca9", docket_number="25-2039", fields=["caseName", "docketNumber", "dateFiled", "docket_id"])`
   - Returned 1 result: *Shilling, et al. v. Trump, et al.*, No. `25-2039`, `docket_id = 69811434`.
5. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 69583866, "order_by": "-date_filed", "fields": ["entry_number", "date_filed", "description"]})` (and a 15-result check on the same docket)
   - Returned recent D.D.C. docket entries in *Talbott v. Trump* through 2026-12-07, showing active pretrial filings, a Final Pretrial Conference set for 2026-12-07 before Judge Ana C. Reyes, and preparation for trial.
6. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 69811434, "order_by": "-date_filed", "fields": ["entry_number", "date_filed", "description"]})`
   - Returned recent Ninth Circuit docket entries in *Shilling v. Trump*, showing the case calendared for oral argument on January 5, 2027 in Pasadena (not yet argued or decided).
7. `mcp_courtlistener_search(type="o", court="scotus", citation="609 U.S. 324", ...)`
   - Returned 0 results (U.S. Reports page cite not yet indexed).
8. `mcp_courtlistener_search(type="o", court="scotus", case_name="Mullin v. Doe", ...)`
   - Returned transient HTTP 500 error from CourtListener search endpoint.
9. `mcp_courtlistener_search(type="o", court="scotus", case_name="Chiles v. Salazar", ...)`
   - Returned 4 results, including *Chiles v. Salazar*, 146 S. Ct. 1010 (`cluster_id = 10830408`, decided 2026-03-31).
10. `mcp_courtlistener_search(type="o", court="scotus", docket_number="25-1083", fields=["caseName", "dateFiled", "citation", "cluster_id"])`
    - Returned 1 result: *Mullin v. Doe*, 146 S. Ct. 2121 (`cluster_id = 10880242`, decided 2026-06-25).
11. `mcp_courtlistener_call_endpoint(endpoint_id="opinions", num_results=10, query={"cluster": 10880242, "fields": ["id", "type", "author_str"]})`
    - Returned opinion metadata for *Mullin v. Doe* (lead opinion, Thomas concurrence, Kagan/Sotomayor/Jackson dissent).
12. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 69800554, "order_by": "-date_filed", "fields": ["entry_number", "date_filed", "description"]})`
    - Returned recent D.C. Circuit docket entries in *Talbott v. USA*, No. 25-5087, showing the November 17, 2026 per curiam order denying the Government's motion to stay the mandate (Judge Walker dissenting) and issuing the mandate forthwith.
13. `mcp_courtlistener_search_document(opinion_id=11549205, query="equal protection")` and `mcp_courtlistener_search_document(opinion_id=11347761, query="Hawaii")`
    - Both returned `"No text is available for this document."` for *Mullin v. Doe* opinion IDs on CourtListener.

## 3. Web Searches (`mcp_websearch_web_search`)

1. `query: ""26-272" "Talbott" Supreme Court relist OR conference December 2026"`
   - Returned news snippets confirming District Judge Ana Reyes certified a class action in *Talbott* on December 3, 2026, and docket metadata for No. 26-272. (Note: one search snippet returned a title/metadata link to this project's own public case page on `fedcourts.ai` showing only docket dates and case description—no forecast probability or disposition appeared in the snippet, and the page was never fetched or opened.)
2. `query: ""Shilling v. Trump" OR "Shilling v. United States" "25-2039" Ninth Circuit 2026"`
   - Returned CourtListener docket and amicus brief links for *Shilling*, No. 25-2039.
3. `query: ""Talbott" "25-5087" mandate stay D.C. Circuit November 2026"`
   - Returned filings on the July 2026 opposition to the motion to stay the mandate in No. 25-5087.
4. `query: ""United States v. Talbott" "26-272" SCOTUSblog OR Howe December 2026"`
   - Returned SCOTUSblog case page metadata for *United States v. Talbott* (26-272).
5. `query: ""26-272" OR "Talbott" "relist" OR "Dec. 7, 2026" OR "December 7, 2026" Supreme Court order list"`
   - Confirmed No. 26-272 remained pending (not decided on the Dec. 7, 2026 order list, instead relisted for Dec. 11).
6. `query: ""Mullin v. Doe" Supreme Court 2026 equal protection OR rational basis"`
   - Returned Justia / Cornell LII summaries of *Mullin v. Doe*, No. 25-1083 (609 U.S. ___ / 146 S. Ct. 2121, June 25, 2026), regarding Temporary Protected Status (TPS) statutory bars and Fifth Amendment equal-protection claims.
7. `query: ""United States v. Shilling" "145 S. Ct. 2695" 2025 Supreme Court stay"`
   - Confirmed the May 6, 2025 Supreme Court stay order in *United States v. Shilling*, 145 S. Ct. 2695 (2025), with Justices Sotomayor, Kagan, and Jackson noting dissent.
8. `query: ""26-272" OR "Talbott" "Wilkins" "mandate" November 17 2026"`
   - Returned SCOTUSblog metadata noting the case as a major issue pending for the OT 2026 oral argument docket.
9. `query: ""Talbott" "motion to stay" OR "bench trial" "January 4, 2027" OR "Jan. 4, 2027""`
   - Confirmed news coverage (Dec. 5, 2026) reporting Judge Reyes's December 3, 2026 class-certification ruling in *Talbott* and the January 4, 2027 bench trial date in D.D.C.
