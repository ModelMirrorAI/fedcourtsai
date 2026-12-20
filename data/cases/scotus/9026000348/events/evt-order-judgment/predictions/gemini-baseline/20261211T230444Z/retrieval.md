# Retrieval Log — `scotus/9026000348` (`evt-order-judgment`)

All lookups consulted or attempted beyond the provisioned case record (`data/cases/scotus/9026000348/record/`, `event.yaml`, `.github/prompts/predict.md`, `schemas/*.schema.json`, and `metrics/statpack.md`) are listed below.

## 1. `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000348" --event "evt-order-judgment" --role predictor`
   - Transfer line: none (`paths` command).
   - Result: Resolved predictor paths (`case_id: scotus/9026000348`, `corpus: corpus/corpus.db`, `event: data/cases/scotus/9026000348/events/evt-order-judgment/event.yaml`).
2. `uv run fedcourts query --help`
   - Transfer line: none (`--help`).
   - Result: Displayed structured query flags and usage rules.
3. `uv run fedcourts query --court scotus --docket-number 26-304`
   - Transfer line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned 1 row (`scotus/9026000304`, *United States v. Devonte Devon Jackson, et al.*, `disposition: "granted"`, `date_cert_granted: "2026-12-11"`, originating from `ca9` Nos. `25-6214, 25-6470, 25-6223, 25-6475, 25-6224, 25-6465`).
4. `uv run fedcourts query --court scotus --citation "580 U.S. 288"`
   - Transfer line: `ranged corpus reads: 9 GET(s), 2359296 byte(s)`
   - Result: Returned 0 rows, with note explaining `citations` matches a row's own parallel citations across 195 SCOTUS rows carrying reporter citations.
5. `uv run fedcourts query --court scotus --disposition granted --limit 10`
   - Transfer line: `ranged corpus reads: 34 GET(s), 8716288 byte(s)`
   - Result: Returned 10 most recent granted SCOTUS dockets (recent OT2026 grants including December 11, 2026 grants).
6. `uv run fedcourts query --court scotus --disposition granted --attorney "D. John Sauer" --limit 15` *(attempted, failed usage)*
   - Transfer line: none (CLI usage error before corpus read).
   - Result: Failed with `No such option: --attorney`; re-issued below with supported flags.
7. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 15`
   - Transfer line: `ranged corpus reads: 5 GET(s), 1310720 byte(s)`
   - Result: Returned 15 granted 2020s-era SCOTUS dockets (`26-199`, `26-304`, `26-348`, and contemporaneous OT2026 grants).
8. `uv run fedcourts query --court scotus --disposition granted --decided-before 2026-09-01 --limit 15`
   - Transfer line: `ranged corpus reads: 25 GET(s), 6553600 byte(s)`
   - Result: Returned 15 resolved granted SCOTUS rows decided before `2026-09-01` (late OT2025 substantive applications and granted dockets).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", citation="580 U.S. 288", fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions"])`
   - Result: `count: 3`; lead hit *Nat'l Labor Relations Bd. v. SW Gen., Inc.*, 580 U.S. 288 (`cluster_id: 4376985`, `opinion_id: 4154238`, decided `2017-03-21`, Chief Justice Roberts).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Trump v. Slaughter", fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions"])`
   - Result: `count: 1`; *Trump v. Slaughter*, 146 S. Ct. 2283 (`cluster_id: 10881681`, decided `2026-06-29`, majority opinion by Chief Justice Roberts; dissent by Justice Sotomayor joined by Justices Kagan and Jackson).
3. `mcp_courtlistener_search(type="o", q=""3345(a)(1)" AND "first assistant"", filed_after="2025-10-01", fields=["caseName", "court_id", "dateFiled", "citation", "judge", "cluster_id", "opinions"])`
   - Result: `count: 10`; returned *In Re Grand Jury Subpoenas to the Office of the New York State Attorney General* (`ca2`, `2026-08-21`, `opinion_id: 11422024`), *United States v. Salazar Del Real* / *United States v. Jackson* (`ca9`, `2026-08-17`, `opinion_id: 11419516`), *United States v. Tran* (`ca9`, `2026-11-25`, `opinion_id: 11540547`), *United States v. Julien Giraud, Jr.*, 160 F.4th 390 (`ca3`, `2025-12-01`, `opinion_id: 11826437`), *Widakuswara v. Lake* (`dcd`, `2026-03-07`), and related district court FVRA opinions.
4. `mcp_courtlistener_read_document(opinion_id=4154238, chunk_index=[0, 1, 2, 3])`
   - Result: Read chunks `0–3` (of `13`, `103,550` chars) of *NLRB v. SW General, Inc.*, 580 U.S. 288 (2017) (syllabus, statutory background of the 1868 Vacancies Act, 1997 DOJ delegation dispute, 1998 FVRA enactment, and opening textual analysis).
5. `mcp_courtlistener_read_document(opinion_id=11419516, chunk_index=[0, 1, 2])`
   - Result: Read chunks `0–2` (of `11`, `83,735` chars) of *United States v. Jackson*, Nos. 25-6214 et al. (9th Cir. Aug. 17, 2026) (panel of Judges Sidney R. Thomas and Eric D. Miller and District Judge Stanley Blumenfeld, Jr.; opinion by Judge Miller; factual background on Sigal Chattah in D. Nev.).
6. `mcp_courtlistener_read_document(opinion_id=11540547, chunk_index=[0, 1])` *(attempted, text unavailable)*
   - Result: Returned `error: "No text is available for this document."` (*United States v. Tran*, 9th Cir.).
7. `mcp_courtlistener_read_document(opinion_id=11826437, chunk_index=[0, 1, 2])` *(attempted, text unavailable)*
   - Result: Returned `error: "No text is available for this document."` (*United States v. Julien Giraud, Jr.*, 3d Cir.).
8. `mcp_courtlistener_read_document(opinion_id=11419516, chunk_index=[6, 7, 8, 9, 10])`
   - Result: Read chunks `6–10` of *United States v. Jackson* (9th Cir. Aug. 17, 2026) (unanimous 3–0 holdings rejecting DOJ's reading of 5 U.S.C. § 3345(a)(1), giving no *Skidmore* weight to the 2001 OLC opinion, rejecting congressional acquiescence, and holding under 5 U.S.C. § 3347(a)–(b) that wholesale delegation of U.S. Attorney functions violates the FVRA).
9. `mcp_courtlistener_read_document(opinion_id=4154238, chunk_index=[8, 9, 10, 11, 12])`
   - Result: Read chunks `8–12` of *NLRB v. SW General, Inc.*, 580 U.S. 288 (2017) (Justice Thomas's Appointments Clause concurrence distinguishing inferior from principal officers, and Justice Sotomayor's dissent joined by Justice Ginsburg).
10. `mcp_courtlistener_search(type="o", court=["ca1","ca2","ca3","ca4","ca5","ca6","ca7","ca8","ca9","ca10","ca11","cadc","cafc"], q=""3347" AND "3345"", filed_after="2025-11-01", fields=["caseName", "court_id", "dateFiled", "citation", "judge", "cluster_id", "opinions"])`
    - Result: `count: 0` (multi-court filter returned 0 hits).
11. `mcp_courtlistener_read_document(opinion_id=11419516, chunk_index=[3, 4, 5])`
    - Result: Read chunks `3–5` of *United States v. Jackson* (9th Cir. Aug. 17, 2026) (history of 28 U.S.C. § 546 and textual/structural analysis of 5 U.S.C. § 3345(a)(1)–(3)).
12. `mcp_courtlistener_search(type="o", court="ca4", case_name="United States v. James", fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions"])`
    - Result: `count: 479` unrelated criminal opinions (*United States v. James Gould*, *United States v. James Ervin, Jr.*, etc.), confirming no published Fourth Circuit merits opinion yet in *United States v. Letitia James*.
13. `mcp_courtlistener_search(type="d", court="ca4", docket_number="25-4673", fields=["caseName", "dateFiled", "docketNumber", "docket_id"])`
    - Result: `count: 1`; *United States v. Letitia James*, No. 25-4673 (`docket_id: 72065734`, docketed `2025-12-22`).
14. `mcp_courtlistener_read_document(opinion_id=11419516, chunk_index=[8, 9, 10])`
    - Result: Re-read chunks `8–10` of *United States v. Jackson* (cached) to verify Section II.B's treatment of 5 U.S.C. § 3347(a)–(b) and *Arthrex, Inc. v. Smith & Nephew, Inc.*.
15. `mcp_courtlistener_search(type="o", citation="35 F.4th 1328", fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions"])`
    - Result: `count: 1`; *Arthrex, Inc. v. Smith & Nephew, Inc.*, 35 F.4th 1328 (Fed. Cir. `2022-05-27`, `cluster_id: 6472720`, `opinion_id: 11870255`, Chief Judge Moore and Judges Reyna and Chen).
16. `mcp_courtlistener_read_document(opinion_id=11870255, chunk_index=[1, 2])` *(attempted, text unavailable)*
    - Result: Returned `error: "No text is available for this document."`
17. `mcp_courtlistener_read_document(opinion_id=6344831, chunk_index=[0, 1, 2])` *(attempted, text unavailable)*
    - Result: Returned `error: "No text is available for this document."`
18. `mcp_courtlistener_search(type="o", citation="160 F.4th 390", fields=["caseName", "dateFiled", "citation", "judge", "cluster_id"])`
    - Result: `count: 1`; *United States v. Julien Giraud, Jr.*, 160 F.4th 390 (3d Cir. `2025-12-01`, `cluster_id: 10745263`, panel: Judges Smith, Fisher, and Restrepo).
19. `mcp_courtlistener_read_document(opinion_id=4154238, chunk_index=[4, 5, 6])`
    - Result: Read chunks `4–6` of *NLRB v. SW General, Inc.*, 580 U.S. 288 (2017) (Chief Justice Roberts's textual analysis of 5 U.S.C. § 3345(b)(1) and rejection of OLC/GAO guidance and 112 post-1998 executive examples).

## 3. Web Searches

None attempted.
