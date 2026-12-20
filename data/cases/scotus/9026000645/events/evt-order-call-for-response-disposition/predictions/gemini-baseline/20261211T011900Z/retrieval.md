# Retrieval Log

All external lookups beyond the provisioned `record/` inputs and committed repository artifacts (`metrics/statpack.md`, `metrics/statpack.json`, `metrics/amicus-line.json`, `docs/salience.md`) are listed below, including rate-limited or failed calls. No lookup queried the Supreme Court disposition, subsequent history, or any external forecast of No. 26-645.

## 1. Corpus CLI (`fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 24-1180`
   - Transport stats: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: 1 row (`scotus/71639364`, *Corrine Morgan Thomas, et al. v. Humboldt County, California, et al.*, No. 24-1180, cert denied `2025-10-14`, `distribution_count: 3`, three cert-stage amici: Cato Institute, The Buckeye Institute, and Professors Steven G. Calabresi & Gary S. Lawson / Landmark Legal Foundation).
2. `uv run fedcourts query --court scotus --party "Colorado" --limit 10`
   - Transport stats: none (CLI flag error: `No such option: --party`, exit code 2).
3. `uv run fedcourts query --court scotus --citation "241 U.S. 211" --limit 10`
   - Transport stats: `ranged corpus reads: 9 GET(s), 2359296 byte(s)`
   - Result: 0 rows (`note: citations filter: only 195 row(s) in scope (scotus) carry any reporter citation at all, and the column holds a case's OWN parallel cites`).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", citation="529 P.3d 599", fields=["caseName", "citation", "cluster_id", "court_id", "dateFiled", "opinions"])`
   - Result: 2 matches; identified *State of Colorado, ex rel. Philip J. Weiser v. Center for Excellence in Higher Education, Inc.*, 529 P.3d 599 (Colo. May 15, 2023), `cluster_id: 11313250`, `opinion_id: 11965256`.
2. `mcp_courtlistener_search(type="o", citation="499 P.3d 1081", fields=["caseName", "citation", "cluster_id", "court_id", "dateFiled", "opinions"])`
   - Result: 1 match; identified *Colorado v. Center for Excellence*, 2021 COA 117, 499 P.3d 1081 (Colo. Ct. App. Aug. 2021), `cluster_id: 5064996`, `opinion_id: 11878539`.
3. `mcp_courtlistener_search(type="o", court="scotus", case_name="Thomas v. Humboldt", fields=["caseName", "citation", "cluster_id", "court_id", "dateFiled", "opinions"])`
   - Result: 0 matches (`count: 0`).
4. `mcp_courtlistener_search_document(opinion_id=[11965256, 11878539], query="Seventh Amendment", snippet_size=500)`
   - Result: HTTP 429 rate-limit error (`25/min`).
5. `mcp_courtlistener_search_document(opinion_id=[11965256, 11878539], query="jury", snippet_size=500)`
   - Result: HTTP 429 rate-limit error (`25/min`).
6. `mcp_courtlistener_search(type="o", court="scotus", q="Bombolis", filed_after="2025-01-01", fields=["caseName", "citation", "cluster_id", "court_id", "dateFiled", "docketNumber", "opinions"])`
   - Result: HTTP 429 rate-limit error (`25/min`).
7. `mcp_courtlistener_search_document(opinion_id=[11965256, 11878539], query="jury", snippet_size=700)`
   - Result: HTTP 429 rate-limit error (`25/min`).
8. `mcp_courtlistener_search_document(opinion_id=[11965256, 11878539], query="jury", snippet_size=800)`
   - Result: HTTP 429 rate-limit error (`25/min`).
9. `mcp_courtlistener_read_document(opinion_id=11965256, chunk_index=[1, 2], chunk_size=8000)`
   - Result: HTTP 429 rate-limit error (`25/min`).
10. `mcp_courtlistener_read_document(opinion_id=11965256)`
    - Result: HTTP 429 rate-limit error (`25/min`).
11. `mcp_courtlistener_search_document(opinion_id=11878539, query="Seventh Amendment", snippet_size=800)`
    - Result: Succeeded; CourtListener reported `"No text is available for this document."`
12. `mcp_courtlistener_search_document(opinion_id=11965256, query="Seventh", snippet_size=1500)`
    - Result: Succeeded; CourtListener reported `"No text is available for this document."`

## 3. Web Searches (`mcp_websearch_web_search`) and Web Fetches (`web_fetch`)

1. `mcp_websearch_web_search(query='"2023 CO 23" "jury" "Center for Excellence"', max_results=5)`
   - Result: Returned FindLaw page for *State ex rel. Weiser v. Center for Excellence in Higher Education, Inc.*, 2023 CO 23, 529 P.3d 599, with snippets from ¶¶ 28–37.
2. `mcp_websearch_web_search(query='"Thomas v. Humboldt County" "Bombolis" Gorsuch', max_results=5)`
   - Result: Returned LawDiver and ArkLegal pages for *Thomas v. Humboldt County*, No. 24-1180 (Oct. 14, 2025), quoting Justice Gorsuch's solo statement respecting denial of certiorari.
3. `mcp_websearch_web_search(query='site:caselaw.findlaw.com/court/co-supreme-court/2200569.html "Seventh" OR "constitution" OR "jury"', max_results=5)`
   - Result: Returned FindLaw snippet of `2023 CO 23` ¶¶ 37–39 and ¶¶ 55–56 (distinguishing *Tull v. United States* because Colorado has no constitutional civil jury right).
4. `web_fetch` on `https://caselaw.findlaw.com/court/co-supreme-court/2200569.html`
   - Result: Extracted summary of Part II.B (¶¶ 33–56) of `2023 CO 23`, confirming the Colorado Supreme Court analyzed the jury demand under C.R.C.P. 38's equitable/legal framework and distinguished *Tull*.
5. `mcp_websearch_web_search(query='"2021 COA 117" "Seventh Amendment" OR "Tull" OR "jury"', max_results=5)`
   - Result: Returned general *Tull v. United States* commentary links.
6. `web_fetch` on `https://caselaw.findlaw.com/court/co-supreme-court/2200569.html` (requesting verbatim ¶¶ 50–56)
   - Result: Failed with HTTP `403 Forbidden`.
7. `web_fetch` on `https://arklegal.ai/case/federal/1359147/thomas-v-humboldt-cty`
   - Result: Retrieved the full text of Justice Gorsuch's solo statement respecting the denial of certiorari in *Thomas v. Humboldt County*, No. 24-1180, 146 S. Ct. 27 (Oct. 14, 2025).
8. `mcp_websearch_web_search(query='"2021 COA 117" "Center for Excellence" "jury"', max_results=5)`
   - Result: Returned Justia and ArkLegal links for *Colorado v. Center for Excellence*, 2021 COA 117, 499 P.3d 1081 (Colo. Ct. App. Aug. 26, 2021).
9. `web_fetch` on `https://arklegal.ai/case/state/5010826/v-center-for-excellence`
   - Result: Extracted Part II (¶¶ 57–71) of `2021 COA 117`, confirming Defendants argued solely under Colorado C.R.C.P. 38 with no mention of the Seventh Amendment, Fourteenth Amendment, or *Bombolis*.
10. `mcp_websearch_web_search(query='"Blue Beach Bungalows" "Seventh Amendment" OR "certiorari"', max_results=5)`
    - Result: Returned Delaware Supreme Court opinion and briefing in *Blue Beach Bungalows DE, LLC v. Department of Justice Consumer Protection Unit*, 351 A.3d 1007 (Del. Dec. 30, 2025).
11. `mcp_websearch_web_search(query='"Ball v. Department of Health" "Seventh Amendment" OR "Bombolis"', max_results=5)`
    - Result: Returned *Ball v. New York State Department of Health*, 253 A.D.3d 89, 256 N.Y.S.3d 430 (N.Y. App. Div. 3d Dep't 2026), confirming active state appellate test litigation in which Seventh Amendment incorporation was pleaded directly from the trial court onward.
