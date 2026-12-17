# Retrieval Log

Mode: `forward` (`decided_before: null`, `cutoff: "2026-12-17"`, snapshot `2026-12-16.json`). No external predictions or forecasts of this case were sought or encountered.

## 1. Corpus Lookups (`fedcourts query`)

1. `uv run fedcourts query --court scotus --era roberts --limit 10` (chained with `&&` before two citation queries)
   - **Stderr / Result:** Failed with `Unknown era 'roberts'; an era is one decade token — not a court, a Term or a date range` and printed `--help` vocabulary; subsequent chained commands did not execute. No `ranged corpus reads:` line printed.
2. `uv run fedcourts query --court scotus --docket-number 26-96 --include-open && uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10 && uv run fedcourts query --court scotus --citation "587 U.S. 329" --limit 5`
   - **Stderr:**
     - `ranged corpus reads: 21 GET(s), 5505024 byte(s)` (first run before page cache; on stderr re-check with `>/dev/null`: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`, `ranged corpus reads: 1 GET(s), 262144 byte(s)`, `ranged corpus reads: 7 GET(s), 1835008 byte(s)`, plus `note: citations filter: only 195 row(s) in scope (scotus) carry any reporter citation at all...`)
   - **Result:** Returned companion docket `scotus/9026000096` (*Department of the Interior, et al. v. Shoshone-Bannock Tribes of the Fort Hall Reservation, et al.*, No. 26-96, `disposition: "granted"`, `date_cert_granted: "2026-12-16"`, `distribution_count: 2`), 10 recent 2020s granted SCOTUS docket rows, and 0 rows on `"587 U.S. 329"`.
3. `uv run fedcourts query --court scotus --era 2020s --disposition vacated --limit 10` (chained with `&&` before `--disposition reversed`)
   - **Stderr / Result:** Failed with `Unknown disposition 'vacated'; choose one of: granted, denied, granted-in-part, gvr, summary-reversal, dismissed, withdrawn, other`; subsequent chained command did not execute. No `ranged corpus reads:` line printed.
4. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
   - **Stderr:** `ranged corpus reads: 3 GET(s), 786432 byte(s)`
   - **Result:** Returned 15 recent 2020s granted SCOTUS corpus records (including companion No. 26-96 and prior granted petitions) for disposition-pattern review.
5. `uv run fedcourts query --court scotus --docket-number 26-96 --include-open >/dev/null && uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10 >/dev/null && uv run fedcourts query --court scotus --citation "587 U.S. 329" --limit 5 >/dev/null`
   - **Stderr:**
     - `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
     - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
     - `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - **Result:** Re-ran with stdout redirected to capture all three individual stderr `ranged corpus reads:` lines cleanly for this log.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="ca9", docket_number="23-35543", fields=["cluster_id", "caseName", "dateFiled", "opinions", "judge"])`
   - **Result:** 2 clusters returned: `10658688` (Aug. 22, 2025 Ninth Circuit panel opinion and dissent, 153 F.4th 748) and `10912687` (Apr. 21, 2026 Ninth Circuit order denying rehearing en banc, 165 F.4th 1013, opinions `11855301`, `11855302`, `11855303`, `11855304`).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Corporacion CIMEX", filed_after="2025-10-01", fields=["cluster_id", "caseName", "dateFiled", "citation", "opinions", "judge"])`
   - **Result:** 0 results (unaccented `Corporacion` did not match `case_name`).
3. `mcp_courtlistener_read_document(opinion_id=11855301)`
   - **Result:** Full text (12,727 chars) of Judge Collins's dissent from denial of rehearing en banc in *Shoshone-Bannock Tribes v. USDOI* (which was truncated in `appendix.txt` by the 150k char cap), including analysis of FLPMA § 703(a)'s repeal of the 1926 Fort Hall exchange statute (44 Stat. 566).
4. `mcp_courtlistener_read_document(opinion_id=11855302)`
   - **Result:** Full text (59,623 chars) of Judge Tung's dissent from denial of rehearing en banc, joined by Judges Callahan, Bennett, R. Nelson, Bumatay, and VanDyke.
5. `mcp_courtlistener_read_document(opinion_id=11855304)`
   - **Result:** Full text (6,232 chars) of Judges Friedland and Kennelly's statement respecting denial of rehearing en banc.
6. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2025-10-01", q='"one Congress cannot bind another"', fields=["cluster_id", "caseName", "dateFiled", "citation", "opinions", "judge"])`
   - **Result:** 1 result: *Exxon Mobil Corp. v. Corporación Cimex, S. A. (Cuba)*, 146 S. Ct. 1909 (filed June 23, 2026), cluster `10878536`.
7. `mcp_courtlistener_read_document(opinion_id=11855303)`
   - **Result:** Full text (5,081 chars) of Judge Tung's separate statement respecting denial of rehearing en banc responding to Judges Friedland and Kennelly.
8. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=10878536, fields=["id", "case_name", "date_filed", "judges", "sub_opinions"])`
   - **Result:** Returned cluster metadata for *Exxon Mobil Corp. v. Corporación Cimex* listing sub-opinions `11554350`, `11554351`, and `11346053`.
9. `mcp_courtlistener_read_document(opinion_id=11554350, chunk_index=[0, 1], chunk_size=8000)`
   - **Result:** Chunks 0–1 of 8 of Justice Kavanaugh's majority opinion in *Exxon Mobil Corp. v. Corporación Cimex* (61,226 chars total).
10. `mcp_courtlistener_read_document(opinion_id=11554350, chunk_index=[4, 5, 6, 7], chunk_size=8000)`
    - **Result:** Chunks 4–7 of 8 of Justice Kavanaugh's majority opinion in *Exxon Mobil* (discussing statutory coexistence, anti-entrenchment, and anti-magic-words principles).
11. `mcp_courtlistener_read_document(opinion_id=11554351, chunk_index=0, chunk_size=8000)`
    - **Result:** Failed with HTTP 429 rate-limit error (`25/min. Expected available in 3 seconds`).
12. `mcp_courtlistener_read_document(opinion_id=11346053, chunk_index=0, chunk_size=8000)`
    - **Result:** Failed with HTTP 429 rate-limit error (`25/min. Expected available in 3 seconds`).
13. `mcp_courtlistener_read_document(opinion_id=11554351, chunk_index=0, chunk_size=4000)`
    - **Result:** Failed with HTTP 429 rate-limit error (`25/min. Expected available in 1 second`).
14. `mcp_courtlistener_read_document(opinion_id=11346053, chunk_index=0, chunk_size=4000)`
    - **Result:** Failed with HTTP 429 rate-limit error (`25/min. Expected available in 1 second`).
15. `mcp_courtlistener_read_document(opinion_id=11554351, chunk_index=0, chunk_size=4000)`
    - **Result:** Chunk 0 of 8 of Justice Kagan's dissent in *Exxon Mobil*, joined by Justices Sotomayor and Jackson (confirming the 6–3 vote split).
16. `mcp_courtlistener_read_document(opinion_id=11346053, chunk_index=0, chunk_size=4000)`
    - **Result:** Returned `"No text is available for this document."`
17. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2023-01-01", q='"Indian" AND ("treaty" OR "Tribe" OR "reservation")', fields=["cluster_id", "caseName", "dateFiled", "citation", "judge"])`
    - **Result:** 30 results, confirming authorship and recent Indian-law cases (*Arizona v. Navajo Nation*, 599 U.S. 555 (2023); *Haaland v. Brackeen*, 599 U.S. 255 (2023); *Lac du Flambeau Band of Lake Superior Chippewa Indians v. Coughlin*, 599 U.S. 382 (2023); *Becerra v. San Carlos Apache Tribe*, 602 U.S. 222 (2024)).
18. `mcp_courtlistener_search(type="o", court="scotus", q='"1702(e)" OR "Federal Land Policy and Management Act"', fields=["cluster_id", "caseName", "dateFiled", "citation", "judge"])`
    - **Result:** 13 SCOTUS FLPMA decisions (*Marvin M. Brandt Revocable Trust v. United States*, 572 U.S. 93 (2014); *Norton v. Southern Utah Wilderness Alliance*, 542 U.S. 55 (2004); *United States v. Locke*, 471 U.S. 84 (1985); etc.).
19. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2022-01-01", q='"alternative grounds" AND ("vacate the judgment" OR "reverse the judgment")', fields=["cluster_id", "caseName", "dateFiled", "citation", "judge"])`
    - **Result:** 7 results (*Ames v. Ohio Department of Youth Services*, 605 U.S. 303 (2025); *Ciminelli v. United States*, 598 U.S. 306 (2023); *FDA v. Wages and White Lion Investments, LLC*, 604 U.S. 542 (2025)).
20. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=10599010, fields=["id", "case_name", "sub_opinions"])`
    - **Result:** Cluster metadata for *Ames v. Ohio Department of Youth Services*, sub-opinion `11065598`.
21. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=10371320, fields=["id", "case_name", "sub_opinions"])`
    - **Result:** Cluster metadata for *FDA v. Wages and White Lion Investments, LLC*, sub-opinions `11547798`, `11547799`, `10837908`.
22. `mcp_courtlistener_search_document(opinion_id=[11065598, 11547798], query="alternative grounds")`
    - **Result:** 1 snippet each in *Ames* and *Wages and White Lion* showing how the Court handles unreached alternative grounds for affirmance.
23. `mcp_courtlistener_read_document(opinion_id=11065598, chunk_index=4, chunk_size=8000)`
    - **Result:** Read *Ames* disposition (`"the judgment below is vacated, and the case is remanded"` where alternative grounds were unaddressed by the Court of Appeals).
24. `mcp_courtlistener_read_document(opinion_id=11547798, chunk_index=16, chunk_size=8000)`
    - **Result:** Read *Wages and White Lion* footnotes declining to reach alternative grounds not passed on below.
25. `mcp_courtlistener_read_document(opinion_id=11547798, chunk_index=15, chunk_size=8000)`
    - **Result:** Read *Wages and White Lion* disposition (`"vacate the judgment of the Court of Appeals and remand"`).
26. `mcp_courtlistener_read_document(opinion_id=11554350, chunk_index=7, chunk_size=8000)`
    - **Result:** Read *Exxon Mobil* disposition (`"We reverse the judgment of the U. S. Court of Appeals for the D. C. Circuit and remand"`).

## 3. Web Searches (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search(query='"Blackrock Land Exchange" NDAA 2026 OR 2027', max_results=5)`
   - **Result:** Returned Aug. 6, 2026 coalition letter opposing S. 4784 § 1091(b) (FY27 NDAA ratification of Blackrock Land Exchange), BLM's Aug. 13, 2020 Record of Decision press release, and an FY27 NDAA tracker confirming the FY2027 NDAA had not been enacted into law.
2. `mcp_websearch_web_search(query='"Simplot" OR "Shoshone-Bannock" "NDAA" December 2026', max_results=5)`
   - **Result:** Returned Dec. 8, 2026 Wisevoter report and Dec. 11, 2026 Shoshone-Bannock Tribes update regarding FY2027 NDAA land-swap provisions.
3. `mcp_websearch_web_search(query='"encouraging news on December 10, 2026" OR ("Shoshone-Bannock" "December 10, 2026" NDAA)', max_results=5)`
   - **Result:** Returned full snippet of the Shoshone-Bannock Tribes' Dec. 11, 2026 update reporting that House Republican leadership had inserted a Simplot land-transfer rider into the House NDAA draft, that the House floor rule failed 197–224 on Dec. 10, 2026, and that Senate NDAA floor advancement had likewise stalled.
4. `mcp_websearch_web_search(query='"Shoshone-Bannock" "removed" OR "stripped" OR "dropped" NDAA December 2026', max_results=5)`
   - **Result:** Confirmed the proposed 719-acre transfer appeared on p. 3704 of the December 8 NDAA text and that Tribal leaders were lobbying Congress to remove it; no removal or enactment had occurred.
5. `mcp_websearch_web_search(query='"26-96" "26-109" "Shoshone-Bannock" supreme court', max_results=5)`
   - **Result:** Returned supremecourt.gov DocketPDF links for the Oct. 21, 2026 Brief in Opposition and an Aug. 20, 2026 cert-stage amicus brief (no commentary or external forecasts).
6. `mcp_websearch_web_search(query='"NDAA" "December 14, 2026" OR "December 15, 2026" OR "December 16, 2026" House OR Senate', max_results=5)`
   - **Result:** Returned Dec. 13–14, 2026 legislative trackers confirming that H.R. 11244 and S. 4784 remained unpassed in a late-session congressional logjam entering the week of Dec. 14, 2026.
