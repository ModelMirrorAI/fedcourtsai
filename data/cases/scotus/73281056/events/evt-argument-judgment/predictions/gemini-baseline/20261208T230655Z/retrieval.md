# Retrieval Log (`retrieval.md`)

Mode: `forward` (`cutoff: 2026-12-09`, `snapshot_date: 2026-12-08`).

## 1. Local Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --help`
   - Inspected CLI flags and structured filter options before running corpus queries (no ranged corpus reads emitted).
2. `uv run fedcourts query --court scotus --citation "570 U.S. 1" --citation "584 U.S. 756" --citation "557 U.S. 433" --citation "594 U.S. 647" --citation "607 U.S. 71" --limit 10`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned (CLI note reported only 195 SCOTUS rows in scope carry parallel reporter citations in the `citations` column).
3. `uv run fedcourts query --court scotus --docket-number "24A164" && uv run fedcourts query --court scotus --docket-number "24A407"`
   - Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)` (printed on the query run; both queries executed in one chained shell invocation).
   - Result: Returned corpus metadata row `scotus/72416038` (*Republican National Committee, et al. v. Mi Familia Vota, et al.*, No. 24A164, filed 2024-08-09, decided 2024-08-22) and queried No. 24A407 (*Beals v. Virginia Coalition for Immigrant Rights*).
4. `uv run fedcourts query --court ca9 --judge "Bumatay" --judge "Gould" --limit 10`
   - Stderr: `ranged corpus reads: 136 GET(s), 35651584 byte(s)`
   - Result: 0 rows returned in CA9 corpus slice matching both judge filters.
5. `uv run fedcourts query --court scotus --docket-number "25-1019" && uv run fedcourts query --court scotus --docket-number "25-1022"`
   - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (printed on the chained query invocation).
   - Result: Returned corpus rows `scotus/73281059` (*Warren Petersen, President of the Arizona Senate v. Mi Familia Vota*, No. 25-1019) and `scotus/73281063` (*Arizona v. Promise Arizona*, No. 25-1022), confirming both vided companion petitions were distributed for the June 25, 2026 conference and remain unresolved/held pending No. 25-1017.

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="o", court="scotus", docket_number="24A164", fields=["caseName", "docketNumber", "dateFiled", "citation", "cluster_id", "opinions", "snippet"])`
   - `query_id`: `77f20b8f` — Returned 1 result: *Republican National Committee v. Mi Familia Vota*, `145 S. Ct. 108` (filed `2024-08-22`, `cluster_id: 11116720`, `opinion_id: 11639225`).
2. `mcp_courtlistener_search(type="o", court="scotus", docket_number="24A407", fields=["caseName", "docketNumber", "dateFiled", "citation", "cluster_id", "opinions", "snippet"])`
   - `query_id`: `b2db9dc2` — Returned 0 opinion results under docket number `24A407`.
3. `mcp_courtlistener_read_document(opinion_id=11639225)`
   - Returned `"error": "No text is available for this document."` on the stub shadow-docket cluster entry.
4. `mcp_courtlistener_search(type="o", court="scotus", case_name="Beals v. Virginia Coalition for Immigrant Rights", fields=["caseName", "docketNumber", "dateFiled", "citation", "cluster_id", "opinions"])`
   - `query_id`: `44a7d0b0` — Returned 0 results.
5. `mcp_courtlistener_search(type="o", court="scotus", citation="570 U.S. 1", fields=["caseName", "docketNumber", "dateFiled", "citation", "cluster_id", "opinions", "judge"])`
   - `query_id`: `89bdb4e6` — Returned *Arizona v. Inter Tribal Council of Ariz., Inc.*, `570 U.S. 1` (decided `2013-06-17`, No. 12-71; Scalia majority, Thomas and Alito dissents).
6. `mcp_courtlistener_search(type="oa", court="scotus", argued_after="2026-11-29", argued_before="2026-12-09", fields=["caseName", "docketNumber", "dateArgued"], num_results=25)`
   - `query_id`: `b2743ac7` — Returned all 6 cases argued in the December 2026 sitting through 2026-12-08: *Wassily v. Blanche* (`25-842`, 2026-11-30), *Crowther v. Board of Regents* (`25-183`, 2026-11-30), *Jouppi v. Alaska* (`25-246`, 2026-12-01), *Viramontes v. Cook County* (`25-238`, 2026-12-02), *International Partners for Ethical Care, Inc. v. Ferguson* (`25-840`, 2026-12-07), and *Republican National Committee v. Mi Familia Vota* (`25-1017`, 2026-12-08).

## 3. Open-Web Searches (`mcp_websearch_web_search`)

Used strictly to verify the public noted votes on the Supreme Court's August 22, 2024 (`24A164`) and October 30, 2024 (`24A407`) interim stay orders after CourtListener's opinion stub for `11639225` carried no text. No third-party forecasts or odds on `25-1017` surfaced or were consulted.

1. `mcp_websearch_web_search(query=""145 S. Ct. 108" "Mi Familia Vota" "Beals v. Virginia Coalition"", max_results=5)`
   - Returned snippets from the May 26, 2026 Brief in Opposition in No. 25-1017 and a March 25, 2026 district-court filing citing `RNC v. Mi Familia Vota, 145 S. Ct. 108 (2024)` and `Beals v. Va. Coal. for Immigrant Rights, No. 24A407, 2024 WL 4608863 (U.S. Oct. 30, 2024)`.
2. `mcp_websearch_web_search(query=""145 S. Ct. 108" "Thomas" "Gorsuch" "Sotomayor"", max_results=5)`
   - Returned unrelated general commentary articles mentioning Justices Gorsuch and Sotomayor; did not contain the `24A164` order text.
3. `mcp_websearch_web_search(query=""24A164" "August 22, 2024" "Mi Familia Vota"", max_results=5)`
   - Returned the SCOTUSblog docket archive page for `24A164` confirming that on August 22, 2024 the application was granted as to Ariz. Rev. Stat. § 16-121.01(C) and denied as to §§ 16-121.01(E) and 16-127(A).
4. `mcp_websearch_web_search(query=""Justices allow Arizona to enforce proof-of-citizenship law" OR ("24A164" "would deny")", max_results=5)`
   - Returned Amy Howe's August 22, 2024 SCOTUSblog report on `24A164`, confirming the 5–4 stay vote on § 16-121.01(C) (Thomas, Alito, and Gorsuch would have granted the application in full; Sotomayor, Kagan, Barrett, and Jackson would have denied it in full, leaving Roberts and Kavanaugh joining Thomas, Alito, and Gorsuch to stay the injunction as to § 16-121.01(C)).
5. `mcp_websearch_web_search(query=""Beals" "Virginia Coalition for Immigrant Rights" "Sotomayor" "Kagan" "Jackson"", max_results=5)`
   - Returned November 1, 2024 coverage of the October 30, 2024 order in *Beals v. Virginia Coalition for Immigrant Rights* (`24A407`), confirming the 6–3 stay order with noted dissents by Justices Sotomayor, Kagan, and Jackson.
