# Retrieval Log (`retrieval.md`)

All lookups attempted beyond the provisioned files in `data/cases/scotus/9026000304/record/` and `data/cases/scotus/9026000304/events/evt-order-judgment/event.yaml`:

## 1. Local `fedcourts` CLI Calls

1. `uv run fedcourts paths --court "scotus" --docket "9026000304" --event "evt-order-judgment" --role predictor` and `uv run fedcourts query --help`
   - Result: Confirmed `case_id` `scotus/9026000304`, corpus path `corpus/corpus.db`, event path, and `fedcourts query` option flags.
2. `uv run fedcourts query --stage merits --court scotus --party "United States" --limit 25 --decided-before 2026-12-12`
   - Result: Failed (Exit Code 2: `No such option: --stage`).
3. `uv run fedcourts query --stage merits --court scotus --q "Vacancies Appointments Clause" --limit 20 --decided-before 2026-12-12`
   - Result: Failed (Exit Code 2: `No such option: --stage`).
4. `uv run fedcourts query --court scotus --docket-number 26-348 --include-open --full`
   - Stderr / read metrics: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned 1 row for consolidated companion case `scotus/9026000348` (*United States v. Office of the New York State Attorney General*, originating court `ca2` No. `26-156`, counsel D. John Sauer and Donald B. Verrilli Jr., granted `2026-12-11` after 2 distributions).
5. `uv run fedcourts query --court scotus --disposition granted --limit 15 --decided-before 2026-12-12`
   - Stderr / read metrics: `ranged corpus reads: 41 GET(s), 10747904 byte(s)` (chained in same shell invocation as call 4)
   - Result: Returned 15 granted SCOTUS corpus rows prior to `2026-12-12`.
6. `uv run fedcourts query --court scotus --term 2025 --merits-decided --party "United States" --limit 25 --decided-before 2026-12-12`
   - Result: Failed (Exit Code 2: `No such option: --term`).
7. `uv run fedcourts query --court scotus --disposition granted --decided-before 2026-08-01 --limit 40`
   - Stderr / read metrics: `ranged corpus reads: 36 GET(s), 9437184 byte(s)`
   - Result: Returned 40 granted SCOTUS dockets resolved prior to `2026-08-01`.

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="o", court="ca2", case_name="Grand Jury Subpoenas", filed_after="2026-01-01", filed_before="2026-12-12", fields=["caseName","citation","cluster_id","dateFiled","docketNumber","judge","opinions"])`
   - Result: `count: 1` — *In Re Grand Jury Subpoenas to the Office of the New York State Attorney General*, No. `26-156`, `cluster_id: 10913134`, `opinion_id: 11422024`, filed `2026-07-07`.
2. `mcp_courtlistener_search(type="o", court="ca3", case_name="Giraud", filed_after="2025-01-01", filed_before="2026-12-12", fields=["caseName","citation","cluster_id","dateFiled","docketNumber","judge","opinions"])`
   - Result: `count: 1` — *United States v. Julien Giraud, Jr.*, `160 F.4th 390` (3d Cir. `2025-12-01`), `cluster_id: 11343211`, `opinion_id: 11826437`.
3. `mcp_courtlistener_search(type="o", court="scotus", case_name="SW General", fields=["caseName","citation","cluster_id","dateFiled","docketNumber","judge","opinions"])`
   - Result: `count: 0` (abbreviated caption in index).
4. `mcp_courtlistener_read_document(opinion_id=11422024, chunk_index=[0, 1, 2, 3], chunk_size=8000)`
   - Result: Read chunks 0–3 (`143,543` total chars, 18 chunks) of the Second Circuit's opinion in *In re Grand Jury Subpoenas* (standing, non-mootness, and FVRA § 3345(a)(1) background).
5. `mcp_courtlistener_read_document(opinion_id=11422024, chunk_index=[4, 5, 6, 7, 8], chunk_size=8000)`
   - Result: Read chunks 4–8 of *In re Grand Jury Subpoenas* (majority analysis of § 3345(a)(1) and § 3347 delegation/waiver).
6. `mcp_courtlistener_search(type="o", court="scotus", citation="580 U.S. 288", fields=["caseName","citation","cluster_id","dateFiled","judge","opinions"])`
   - Result: `count: 1` — *Nat'l Labor Relations Bd. v. SW Gen., Inc.*, `580 U.S. 288` (`2017-03-21`), `cluster_id: 4369987` (majority opinion `4154238` by Roberts, C.J.; concurrence `9873456` by Thomas, J.; dissent `9873457` by Sotomayor, J.).
7. `mcp_courtlistener_search(type="o", court="scotus", case_name="Slaughter", filed_after="2025-10-01", filed_before="2026-12-12", fields=["caseName","citation","cluster_id","dateFiled","judge","opinions"])`
   - Result: `count: 2` — *Trump v. Slaughter*, `146 S. Ct. 2283` (`2026-06-29`), `cluster_id: 10881681`, and stay order `146 S. Ct. 621` (`2025-12-08`).
8. `mcp_courtlistener_read_document(opinion_id=11422024, chunk_index=[9, 10, 11, 12, 13], chunk_size=8000)`
   - Result: Read chunks 9–13 of *In re Grand Jury Subpoenas* (majority conclusion on Sarcone's sole reliance on "Acting U.S. Attorney" title and forfeiture of disqualification appeal, plus opening half of Judge Michael Park's dissent).
9. `mcp_courtlistener_read_document(opinion_id=11422024, chunk_index=[14, 15, 16, 17], chunk_size=8000)`
   - Result: Read chunks 14–17 of *In re Grand Jury Subpoenas* (remainder of Judge Park's dissent on § 3345(a)(1), presidential transitions, and § 3347/§ 3348 delegation).
10. `mcp_courtlistener_read_document(opinion_id=4154238, chunk_index=[0], chunk_size=8000)`
    - Result: Read chunk 0 (syllabus and 6–2 vote alignment) of *NLRB v. SW General, Inc.*, `580 U.S. 288`.
11. `mcp_courtlistener_read_document(opinion_id=9873456)`
    - Result: Read Justice Thomas's concurrence in *NLRB v. SW General, Inc.* (`66,004` chars) on Appointments Clause implications of FVRA acting designations.
12. `mcp_courtlistener_search(type="o", court="scotus", case_name="Braidwood", filed_after="2025-01-01", filed_before="2026-12-12", fields=["caseName","citation","cluster_id","dateFiled","judge","opinions"])`
    - Result: `count: 5` — *Kennedy v. Braidwood Management, Inc.*, `606 U.S. 748` (`2025-06-27`), `cluster_id: 10776818` (majority `11243405` by Kavanaugh, J.; dissent `11544309` by Thomas, J., joined by Alito and Gorsuch, JJ.).
13. `mcp_courtlistener_search(type="o", court="scotus", case_name="Menocal", filed_after="2025-01-01", filed_before="2026-12-12", fields=["caseName","citation","cluster_id","dateFiled","judge","opinions"])`
    - Result: `count: 5` — *Geo Group, Inc. v. Alejandro Menocal*, `146 S. Ct. 774` (`2026-02-25`), `cluster_id: 11075703` (collateral-order doctrine).
14. `mcp_courtlistener_read_document(opinion_id=11243405, chunk_index=[0], chunk_size=8000)`
    - Result: Read chunk 0 (syllabus) of *Kennedy v. Braidwood Management, Inc.*, `606 U.S. 748`.
15. `mcp_courtlistener_read_document(opinion_id=11544309, chunk_index=[0, 1], chunk_size=8000)`
    - Result: Read chunks 0–1 of Justice Thomas's dissent (joined by Alito and Gorsuch, JJ.) in *Kennedy v. Braidwood Management, Inc.*.
16. `mcp_courtlistener_search_document(opinion_id=11826437, query="3347", snippet_size=500)`
    - Result: Error `"No text is available for this document."` (*United States v. Giraud* PDF not text-extracted on CourtListener).
17. `mcp_courtlistener_search(type="o", court="scotus", case_name="Trump v. United States", filed_after="2024-06-01", filed_before="2024-08-01", fields=["caseName","citation","cluster_id","dateFiled","judge","opinions"])`
    - Result: `count: 2` — *Trump v. United States*, `603 U.S. 593` (`2024-07-01`), `cluster_id: 10600038` (combined opinion `11066626`; sub-opinion stub `11819134`).
18. `mcp_courtlistener_read_document(opinion_id=11819134)`
    - Result: Error `"No text is available for this document."` (text resides in combined opinion `11066626`).
19. `mcp_courtlistener_search_document(opinion_id=11066626, query="515", snippet_size=600)`
    - Result: `3` snippets from Justice Thomas's concurrence in *Trump v. United States*, `603 U.S. at 647–650`, questioning whether `28 U.S.C. §§ 509, 510, 515` create an office or validly authorize officer appointments.

## 3. Web Search MCP Calls (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search(query='"George Kelesis" "U.S. Attorney" Nevada Senate confirmation 2026', max_results=5)`
   - Result: 5 results showing George Kelesis was nominated in Feb. 2026, remained unconfirmed through late 2026, and wrote to President Trump on Dec. 1, 2026 (reported Dec. 3–4, 2026) requesting withdrawal of his nomination.
2. `mcp_websearch_web_search(query='"George Kelesis" withdraw nomination December 2026', max_results=5)`
   - Result: 5 results confirming Kelesis's Dec. 1, 2026 withdrawal request letter citing DOJ inaction.
3. `mcp_websearch_web_search(query='"26-304" "26-348" "Jackson" Supreme Court certiorari December 2026', max_results=5)`
   - Result: 5 results: (a) a Dec. 9, 2026 `llmodds.com` cert-stage market snippet noting both `26-304` and `26-348` had been rescheduled from Dec. 4 to Dec. 11 and describing cert-grant resolution triggers (carried no probabilities and no merits forecast; page was not opened and snippet was disregarded and disclosed in `flags.json`); (b) SCOTUSblog case page for `26-304`; (c) NYOAG Brief in Opposition PDF in `26-348`; (d) Ninth Circuit Nov. 25, 2026 *Essayli* opinion (`26-7372.pdf`); and (e) Bloomberg Law background article on U.S. Attorney challenges.
4. `mcp_websearch_web_search(query='"United States v. Giraud" "3345(a)(1)" "3347" Third Circuit', max_results=5)`
   - Result: 5 commentary and case-summary results detailing the Third Circuit's *Giraud* holdings on `5 U.S.C. §§ 3345(a)(1), 3345(b)(1), and 3347`.
