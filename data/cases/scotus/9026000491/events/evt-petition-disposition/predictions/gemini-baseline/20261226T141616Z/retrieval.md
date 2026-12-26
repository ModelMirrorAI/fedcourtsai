# Retrieval Log

Mode: `forward` (`decided_before: null` in `record/context.json`). All queries strictly avoided seeking any post-snapshot outcome or third-party forecast of `scotus/9026000491`.

## 1. Local `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000491" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Returned canonical cell paths (`case_id: scotus/9026000491`, `corpus: corpus/corpus.db`, `event: data/cases/scotus/9026000491/events/evt-petition-disposition/event.yaml`) and CLI help text.
2. `uv run fedcourts query --court scotus --salience-band federal --term 2026 --limit 25 --log ...` (attempted chained with `--term 2025` and `--q`)
   - Failed immediately with `Error: No such option: --salience-band` (chained commands did not execute).
3. `uv run fedcourts query --court scotus --docket-number 26-426 --include-open --full --log ...` (attempted chained with `26-239`, `24-413`, and `--era 2020s`)
   - Failed immediately with `Error: No such option: --log` (chained commands did not execute).
4. `uv run fedcourts query --help | grep -E -- '--[a-z-]+'`
   - Inspected exact option names on `fedcourts query`.
5. `uv run fedcourts query --court scotus --docket-number 26-426 --include-open`
   - Stderr: `ranged corpus reads: 20 GET(s), 5242880 byte(s)` (via `FEDCOURTS_CORPUS_BACKEND=service`).
   - Returned `scotus/9026000426` (*Department of Homeland Security, et al. v. D. V. D., et al.*), open OT2026 granted merits docket argued Dec. 9, 2026.
6. `uv run fedcourts query --court scotus --docket-number 26-239 --include-open`
   - Executed in the same shell block via `FEDCOURTS_CORPUS_BACKEND=service`.
   - Returned `scotus/9026000239` (*Markwayne Mullin, Secretary of Homeland Security, et al. v. Refugee and Immigrant Center for Education and Legal Services, et al.*), open OT2026 docket granted Nov. 13, 2026.
7. `uv run fedcourts query --court scotus --docket-number 24-413`
   - Executed in the same shell block via `FEDCOURTS_CORPUS_BACKEND=service`.
   - Returned `scotus/72484126` (*Department of Education, et al. v. Career Colleges and Schools of Texas*), OT2024 SG cert petition granted Jan. 10, 2025 limited to Question 1.
8. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Executed in the same shell block via `FEDCOURTS_CORPUS_BACKEND=service`.
   - Returned 10 recent 2020s SCOTUS granted dockets for context on modern grant trajectories.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="Trump v. CASA", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"])`
   - Returned 7 results including cluster `10776816` (*Trump v. CASA, Inc.*, 606 U.S. 831, decided 2025-06-27).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Corner Post v. Board of Governors", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"])`
   - Returned 5 results including cluster `10600040` (*Corner Post, Inc. v. Board of Governors*, 603 U.S. 799, decided 2024-07-01, including Justice Kavanaugh's concurrence, opinion ID `11543366`).
3. `mcp_courtlistener_search_document(opinion_id=[11547744, 11547747], query="vacat", snippet_size=450)`
   - Searched Justice Barrett's majority opinion (`11547744`) and Justice Kavanaugh's concurrence (`11547747`) in *Trump v. CASA, Inc.*; confirmed exact text of Footnote 10 reserving whether 5 U.S.C. § 706(2) authorizes federal courts to vacate federal agency action.
4. `mcp_courtlistener_search(type="o", court="scotus", case_name="United States v. Texas", filed_after="2023-01-01", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"])`
   - Returned 12 results including cluster `9409091` (*United States v. Texas*, 599 U.S. 670, decided 2023-06-23), confirming opinion lineup: Justice Kavanaugh majority (`12071644`), Justice Gorsuch concurrence in the judgment joined by Justices Thomas and Barrett (`12071645`), Justice Barrett concurrence in the judgment joined by Justice Gorsuch (`12071646`), and Justice Alito dissent (`12071647`).

## 3. Open-Web Searches (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search(query='"DHS v. D.V.D." "26-426" Supreme Court', max_results=8)`
   - Returned `supremecourt.gov` docket for No. 26-426 and amicus filings, showing the three granted questions in *DHS v. D.V.D.* (including Question 2 on classwide declaratory relief and APA vacatur under 8 U.S.C. § 1252(f)(1)).
2. `mcp_websearch_web_search(query='"Texas Medical Association" "26-491" "universal vacatur" Supreme Court', max_results=8)`
   - Returned news and legal blog summaries (NCLA, Boston Daily, Hoosier Enquirer) describing the Oct. 14, 2026 SG petition in No. 26-491.
3. `mcp_websearch_web_search(query='"Texas Medical Association" "26-491" SCOTUSblog OR "Landmark Legal" OR "Texas" amicus', max_results=8)`
   - Returned NCLA's Nov. 13, 2026 cert-stage amicus brief PDF snippet urging denial of certiorari and the `supremecourt.gov` docket for No. 26-491 (confirming pending status distributed for Conference of 1/8/2027).
4. `mcp_websearch_web_search(query='"Mullin v. RAICES" "26-239" OR "DHS v. D.V.D." "universal vacatur" OR "706"', max_results=8)`
   - Returned the SG's cert petition and `supremecourt.gov` docket for *Mullin v. RAICES*, No. 26-239 (cert. granted Nov. 13, 2026 limited to Questions 1 and 2).
5. `mcp_websearch_web_search(query='"26-491" "Texas Medical" "Amicus" Texas Ortner vacatur', max_results=8)`
   - Returned Arnold & Porter blog post ("After CASA, Is Universal Vacatur Next on the Chopping Block?") and news summaries of No. 26-491.
6. `mcp_websearch_web_search(query='"DHS v. D.V.D." "December 9, 2026" vacatur "706" OR "1252(f)(1)"', max_results=8)`
   - Returned summaries of *DHS v. D.V.D.* and its Dec. 9, 2026 oral argument confirming its focus on third-country removal notice and 8 U.S.C. § 1252(f)(1).
7. `mcp_websearch_web_search(query='"26-239" "Questions 1 and 2" "RAICES" "Questions Presented"', max_results=8)`
   - Returned issue summaries confirming *Mullin v. RAICES* granted Questions 1 and 2 (lawfulness of Proclamation 10888/guidance and 8 U.S.C. § 1252(f)(1) limits on broad relief, declining Question 3 on class certification). (One snippet carried model odds on the merits of *Mullin v. RAICES*—a different case, not No. 26-491.)
8. `mcp_websearch_web_search(query='"Career Colleges" "24-413" "vacatur" OR "705" OR "Question" Supreme Court granted', max_results=8)`
   - Returned Legal 500 summary, amicus brief, and `supremecourt.gov` docket for No. 24-413 showing Question 2 raised universal preliminary relief under 5 U.S.C. § 705 and the Court granted review Jan. 10, 2025 limited to Question 1 (Higher Education Act merits).
9. `mcp_websearch_web_search(query='"26-491" "Texas, et al." "Texas Medical" amicus vacatur 2026', max_results=8)`
   - Returned NCLA amicus brief and news coverage of No. 26-491.
10. `mcp_websearch_web_search(query='"24-413" "Question 1" "Question 2" "Career Colleges" "705" OR "universal"', max_results=6)`
    - Returned the SG's cert reply brief and docket in *Department of Education v. Career Colleges and Schools of Texas*, No. 24-413.
11. `mcp_websearch_web_search(query='"20261211161003133" OR ("26-491" "Ortner" "Texas" "vacatur" "Brief")', max_results=6)`
    - Returned general news coverage of No. 26-491 (no indexed full text of Texas's Dec. 11, 2026 amicus PDF beyond the excerpt quoted at BIO 33).
