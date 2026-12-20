# Retrieval Log

Mode: `forward` (`context.json`: `mode: "forward"`, `cutoff: null`, `decided_before: null`). No predictions or forecasts of this case were sought or encountered.

## 1. `fedcourts` CLI Calls

1. `uv run fedcourts paths --court scotus --docket 9026000404 --event evt-petition-disposition --role predictor`
   - Result: Resolved `case_id` (`scotus/9026000404`), `corpus` (`corpus/corpus.db`), and `event` path.
2. `uv run fedcourts query --help` (plus `tail`/`sed` inspections of flag text), `uv run fedcourts --help`, `uv run fedcourts qp-similar --help`, `uv run fedcourts similar-questions --help`
   - Result: Inspected CLI subcommands (`qp-similar` does not exist; `similar-questions` and `query` documented).
3. `uv run fedcourts similar-questions --docket 26-404 --limit 5`
   - Result: Exited with code 1 (`the corpus database is missing at corpus/corpus.db; provision it (fedcourts corpus-pull) before matching questions.`). Relied on provisioned `record/same-question.json` instead (`indexed: 16044`, `petitions: []`).
4. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer line: `ranged corpus reads: 34 GET(s), 8912896 byte(s)`
   - Result: Returned 10 recent OT2026/2020s granted cert petitions (e.g., *Abrams v. United States*, `25-1236`, `distribution_count: 3`).
5. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Transfer line: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: Returned 10 recent December 2026 denied SCOTUS dockets.
6. `uv run fedcourts query --court scotus --docket-number 23-1069`
   - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: Returned *Public Utilities Commission of Ohio v. FERC* (`scotus/72479365`, originating CA3 No. 21-3243, `distribution_count: 1`, `disposition: "denied"` on 2024-10-07).
7. `uv run fedcourts query --court scotus --docket-number 24-1304`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned *FirstEnergy Service Company v. FERC* (`scotus/72483808`, involving PJM Interconnection and SG D. John Sauer for FERC, `distribution_count: 1`, `disposition: "denied"` on 2025-11-10).
8. `uv run fedcourts query --court scotus --docket-number 24-1318`
   - Transfer line: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: Returned *American Electric Power Service Corporation v. FERC* (`scotus/72483823`, involving PJM Interconnection and SG D. John Sauer for FERC, `distribution_count: 1`, `disposition: "denied"` on 2025-11-10).
9. `uv run fedcourts query --court scotus --docket-number 24-1262`
   - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: Returned *RDFS, LLC v. FERC* (`scotus/72483762`, originating CA4, `distribution_count: 2`, `disposition: "denied"` on 2025-10-14).
10. `uv run fedcourts query --court scotus --docket-number 23-773`
    - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
    - Result: Returned *Electric Power Supply Association v. FERC* (`scotus/72483114`, originating CADC, `distribution_count: 1`, `disposition: "denied"` on 2024-05-28).

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search` (`type="o"`, `citation="96 F.4th 390"`)
   - Result: 1 match — *PJM Power Providers Group v. FERC*, 96 F.4th 390 (3d Cir. Mar. 12, 2024) (`cluster_id: 9483299`, `opinion_id: 11587953`, Chief Judge Chagares).
2. `mcp_courtlistener_read_document` (`opinion_id=11587953`, `chunk_index=[0, 1, 2, 3]`)
   - Result: Returned `{"error": "No text is available for this document."}`.
3. `mcp_courtlistener_search` (`type="o"`, `court="ca3"`, `case_name="PJM Power Providers"`) and `mcp_courtlistener_get_more_results` (`query_id="3be53fd7"`)
   - Result: 6 matches across the two Third Circuit *PJM Power Providers Group v. FERC* appeals (88 F.4th 250 / `opinion_id: 9926461` by Judge Roth, and 96 F.4th 390 / `opinion_id: 11587953` by Chief Judge Chagares).
4. `mcp_courtlistener_search` (`type="o"`, `citation="608 U.S. 531"`)
   - Result: 7 legacy matches matching partial reporter numbers (`123 S. Ct. 608` / `154 L. Ed. 2d 531`); refined in next query by case name and date.
5. `mcp_courtlistener_read_document` (`opinion_id=9926461`, `chunk_index=[0, 1, 2, 3]`)
   - Result: Read opening chunks of Third Circuit's earlier *PJM Power Providers Group v. FERC* MOPR decision (Nos. 21-3068, 21-3205, 21-3243, amended Jan. 24, 2024).
6. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="FCC v. AT&T"`, `filed_after="2025-01-01"`)
   - Result: 1 match — *FCC v. AT&T*, 146 S. Ct. 1418 (June 4, 2026) (`cluster_id: 10870061`, Roberts, C.J., holding on Seventh Amendment / administrative penalty enforcement structure cited in Petitioner's reply brief).
7. `mcp_courtlistener_search` (`type="o"`, `court="ca3"`, `filed_after="2024-03-10"`, `filed_before="2024-03-15"`)
   - Result: 4 matches confirming `cluster_id: 9483299` is the sole CourtListener entry for the March 12, 2024 *PJM Power Providers* opinion.
8. `mcp_courtlistener_search` (`type="o"`, `court="ca3"`, `filed_after="2024-01-01"`, `filed_before="2024-06-01"`, `q=""Chagares" "FERC" "retroactive""`)
   - Result: Returned `cluster_id: 9483299` snippet (`96 F.4th 390`).
9. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="opinions"`, `item_id=11587953`, `fields=["id", "type", "download_url", "page_count"]`)
   - Result: Confirmed `download_url: null` and `page_count: null` on opinion `11587953`.
10. `mcp_courtlistener_search` (`type="d"`, `court="scotus"`, `party_name="Federal Energy Regulatory Commission"`, `filed_after="2023-01-01"`)
    - Result: 0 RECAP docket matches (SCOTUS orders are indexed under `type="o"`).
11. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Federal Energy Regulatory Commission"`, `filed_after="2023-01-01"`)
    - Result: 9 matches — recent SCOTUS cert order entries in FERC cases (`24-1318`, `24-1304`, `24-1262`, `23-1069`, `22-1246`, `23-773`, `23-1053`, `22-256`, `22-616`), which were then queried in the corpus above.

## 3. Open-Web Searches (`mcp_websearch_web_search`)

1. `query`: `"PJM Power Providers" "96 F.4th 390" "filed rate doctrine" OR "retroactive"` (`max_results=5`)
   - Result: Retrieved excerpts of *PJM Power Providers Grp. v. FERC*, 96 F.4th 390 (3d Cir. 2024) (vLex) and FERC Commissioner Christie's May 6, 2024 concurrence in Docket No. ER23-729 summarizing the Third Circuit's vacatur of the mid-auction Delmarva South LDA rule change.
2. `query`: `"96 F.4th 390" "399" OR "400" OR "402" "capacity auction in the future" OR "ongoing" OR "Delmarva"` (`max_results=5`)
   - Result: Retrieved excerpts confirming the Third Circuit vacated FERC's tariff order only insofar as it applied to a then-ongoing auction after bidding had closed (96 F.4th at 399–402), plus D.C. Circuit citation of *PJM Power Providers* in *Maryland Office of People's Counsel v. FERC* (Jan. 13, 2026).
3. `query`: `"American Efficient" "Affirmed Energy" bankruptcy FERC 2026` (`max_results=5`)
   - Result: Retrieved July 2026 reporting confirming that following FERC's April 15, 2026 enforcement order (*American Efficient, LLC*, 195 FERC ¶ 61,043, assessing $722M in civil penalties and ~$410M in disgorgement, including $407.7M to PJM), American Efficient LLC filed for Chapter 11 bankruptcy in the Western District of North Carolina on July 20, 2026.
