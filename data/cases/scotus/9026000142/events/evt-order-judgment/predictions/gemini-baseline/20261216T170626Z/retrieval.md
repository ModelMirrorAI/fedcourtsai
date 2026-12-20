# Retrieval Log

All external lookups executed beyond the provisioned case files and committed statpack are listed below in chronological order, including failed CLI attempts and unavailable document records.

## 1. Corpus CLI (`fedcourts`)

*(Free discovery `--help` checks run: `uv run fedcourts --help`, `uv run fedcourts query --help && uv run fedcourts stats --help`.)*

1. `uv run fedcourts corpus schema`
   - **Result**: Failed (`Exit Code: 2`, `No such command 'corpus'`), revealing that the corpus CLI subcommands are top-level `query` and `stats`.
2. `uv run fedcourts query --court scotus --docket-number 26-141`
   - **Read stats**: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - **Result**: Returned 1 row (`scotus/9026000141`, *Donald J. Trump v. E. Jean Carroll*), confirming `disposition: null`, `date_cert_granted: null`, `distributed_for_conference: "2026-12-11"`, and `distribution_count: 2` as of `last_live_polled: "2026-12-16"`.
3. `uv run fedcourts query --court scotus --disposition reversed --limit 10`
   - **Result**: Failed flag validation (`Unknown disposition 'reversed'; choose one of: granted, denied, granted-in-part, gvr, summary-reversal, dismissed, withdrawn, other`).
4. `uv run fedcourts query --court scotus --disposition granted --limit 15`
   - **Read stats**: `ranged corpus reads: 39 GET(s), 10223616 byte(s)`
   - **Result**: Returned 15 OT 2026 granted petitions (including `26-96` and peers granted `2026-12-16`, all with `merits_judgment: null`).
5. `uv run fedcourts query --court scotus --disposition granted --decided-before 2026-07-01 --limit 15`
   - **Read stats**: `ranged corpus reads: 28 GET(s), 7340032 byte(s)`
   - **Result**: Returned 15 OT 2025 granted petitions granted on or before June 30, 2026.

## 2. CourtListener MCP (`courtlistener`)

1. `mcp_courtlistener_read_document(opinion_id=11552680, chunk_index=0, chunk_size=12000)`
   - **Result**: Returned full 1,303-character en banc concurrence by Circuit Judges Merriam and Kahn (joined by Judges Robinson and Pérez) in *Carroll v. Trump* (2d Cir. Apr. 29, 2026), adopting Senior Judge Chin's statement in full.
2. `mcp_courtlistener_read_document(opinion_id=11552681, chunk_index=0, chunk_size=12000)`
   - **Result**: Returned chunk 0 of 15 (177,887 total chars) of Judge Menashi's dissent from the denial of rehearing en banc in *Carroll v. Trump*.
3. `mcp_courtlistener_search(type="o", citation="549 U.S. 225", fields=["caseName", "citation", "cluster_id", "dateFiled", "judge", "opinions"])`
   - **Result**: Returned 10 hits including *Osborn v. Haley*, 549 U.S. 225 (2007) (`cluster_id=145762`, opinions `9435129`, `9435130`, `9435131`, `9435132`).
4. `mcp_courtlistener_search(type="o", citation="515 U.S. 417", fields=["caseName", "citation", "cluster_id", "dateFiled", "judge", "opinions"])`
   - **Result**: Returned 3 hits including *Gutierrez de Martinez v. Lamagno*, 515 U.S. 417 (1995) (`cluster_id=117955`, opinions `9433180`, `9433181`, `9433182`).
5. `mcp_courtlistener_search_document(opinion_id=11552681, query="Chin")`
   - **Result**: Returned 3 matches inside `opinion_id=11552681`, showing Judge Chin's separate concurrence lived in a sibling sub-opinion of cluster `10850252`.
6. `mcp_courtlistener_read_document(opinion_id=9435129, chunk_index=[0, 1], chunk_size=12000)`
   - **Result**: Returned chunks 0–1 of Justice Ginsburg's majority opinion in *Osborn v. Haley*, 549 U.S. 225 (2007).
7. `mcp_courtlistener_read_document(opinion_id=9435132, chunk_index=0, chunk_size=10000)`
   - **Result**: Returned chunk 0 of Justice Scalia's dissent (joined by Justice Thomas) in *Osborn v. Haley*.
8. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=10850252, fields=["id", "case_name", "date_filed", "sub_opinions", "judges"])`
   - **Result**: Returned cluster metadata for the April 29, 2026 Second Circuit en banc order in *Carroll v. Trump*, identifying sub-opinions `11552680`, `11552681`, `11552682`, and `11317632`.
9. `mcp_courtlistener_read_document(opinion_id=9435129, chunk_index=[3, 4, 5], chunk_size=12000)`
   - **Result**: Returned chunks 3–5 of *Osborn v. Haley* majority opinion (conclusiveness of certification for removal and mandatory substitution pending *Lamagno* merits determination).
10. `mcp_courtlistener_read_document(opinion_id=11552682, chunk_index=[0, 1], chunk_size=12000)`
    - **Result**: Returned chunks 0–1 of Senior Judge Chin's statement in support of denial of rehearing en banc in *Carroll v. Trump* (95,762 total chars).
11. `mcp_courtlistener_read_document(opinion_id=9435132, chunk_index=[1, 2], chunk_size=10000)`
    - **Result**: Returned chunks 1–2 of the Scalia/Thomas dissent in *Osborn v. Haley*, confirming the dissent rested solely on 28 U.S.C. § 1447(d) appellate reviewability of remand orders.
12. `mcp_courtlistener_read_document(opinion_id=9433182, chunk_index=0, chunk_size=12000)`
    - **Result**: Returned chunk 0 of Justice Souter's dissent (joined by Chief Justice Rehnquist and Justices Scalia and Thomas) in *Gutierrez de Martinez v. Lamagno*, emphasizing the mandatory force of `"shall be substituted"` in § 2679(d)(1)–(2).
13. `mcp_courtlistener_read_document(opinion_id=11552682, chunk_index=[2, 3], chunk_size=12000)`
    - **Result**: Returned chunks 2–3 of Senior Judge Chin's en banc statement, setting out the full defense of the panel's Westfall Act timing, waiver, and equity holdings (including the argument that `"before trial"` implicitly governs § 2679(d)(1) as well as § 2679(d)(2)).
14. `mcp_courtlistener_search(type="o", court="scotus", q='"Westfall Act" OR "2679(d)"', filed_after="2010-01-01", fields=["caseName", "citation", "cluster_id", "dateFiled", "judge"])`
    - **Result**: Returned 10 Supreme Court opinions from 2010 onward referencing the Westfall Act or § 2679(d), including *Hui v. Castaneda*, 559 U.S. 799 (2010), *Simmons v. Himmelreich*, 578 U.S. 621 (2016), *Tanzin v. Tanvir*, 592 U.S. 43 (2020), *Minneci v. Pollard*, 565 U.S. 118 (2012), and *Hernandez v. Mesa*, 589 U.S. 93 (2020).
15. `mcp_courtlistener_search(type="o", citation="596 U.S. 411", fields=["caseName", "citation", "cluster_id", "dateFiled", "judge"])`
    - **Result**: Returned *Morgan v. Sundance, Inc.*, 596 U.S. 411 (2022) (`cluster_id=6470914`).
16. `mcp_courtlistener_search(type="o", citation="579 U.S. 40", fields=["caseName", "citation", "cluster_id", "dateFiled", "judge"])`
    - **Result**: Returned *Dietz v. Bouldin*, 579 U.S. 40 (2016) (`cluster_id=3211609`).
17. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=145448, fields=["id", "case_name", "date_filed", "sub_opinions", "judges", "syllabus"])`
    - **Result**: Returned cluster metadata for *Hui v. Castaneda* (`opinion_id=145448`).
18. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=6470914, fields=["id", "case_name", "date_filed", "sub_opinions", "judges", "syllabus"])`
    - **Result**: Returned cluster metadata and syllabus for *Morgan v. Sundance, Inc.* (`sub_opinions`: `12064963`, `6343025`).
19. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=3211609, fields=["id", "case_name", "date_filed", "sub_opinions", "judges", "syllabus"])`
    - **Result**: Returned cluster metadata for *Dietz v. Bouldin* (`opinion_id=3211503`).
20. `mcp_courtlistener_read_document(opinion_id=145448, chunk_index=0, chunk_size=10000)`
    - **Result**: Returned chunk 0 of Justice Sotomayor's unanimous opinion in *Hui v. Castaneda*, 559 U.S. 799 (2010).
21. `mcp_courtlistener_read_document(opinion_id=3211503, chunk_index=[0, 1], chunk_size=10000)`
    - **Result**: Returned chunks 0–1 of Justice Sotomayor's opinion in *Dietz v. Bouldin*, 579 U.S. 40 (2016), explaining that a district court's inherent power cannot contradict an express statutory grant or rule.
22. `mcp_courtlistener_read_document(opinion_id=9435129, chunk_index=6, chunk_size=12000)`
    - **Result**: Returned chunk 6 (footnotes 15–17) of *Osborn v. Haley*.
23. `mcp_courtlistener_read_document(opinion_id=9433180, chunk_index=3, chunk_size=15000)`
    - **Result**: Returned chunk 3 (footnotes 8–9) of *Gutierrez de Martinez v. Lamagno*.
24. `mcp_courtlistener_read_document(opinion_id=6343025, chunk_index=1, chunk_size=12000)`
    - **Result**: Returned `"No text is available for this document."` (duplicate opinion record in cluster `6470914`; full text resided in `12064963`).
25. `mcp_courtlistener_read_document(opinion_id=9435129, chunk_index=5, chunk_size=12000)`
    - **Result**: Returned chunk 5 of *Osborn v. Haley*, confirming the judgment line.
26. `mcp_courtlistener_read_document(opinion_id=12064963, chunk_index=1, chunk_size=12000)`
    - **Result**: Returned chunk 1 of Justice Kagan's opinion in *Morgan v. Sundance, Inc.*, 596 U.S. 411 (2022) (waiver requires intentional relinquishment of a known right; judgment vacated and remanded).
27. `mcp_courtlistener_read_document(opinion_id=9433180, chunk_index=2, chunk_size=15000)`
    - **Result**: Returned chunk 2 of *Gutierrez de Martinez v. Lamagno*, 515 U.S. 417, 437 (1995), confirming the judgment line (`reversed` and remanded for District Court scope-of-employment review).

## 3. Open-Web Search MCP (`websearch`)

1. `mcp_websearch_web_search(query='"United States v. Carroll" "26-142" Westfall', max_results=5)`
   - **Result**: Returned 5 pre-grant tracker/reference pages (including SCOTUSblog's case page and a December 11, 2026 `scotusgate.com` conference tracker snippet that included a *cert-stage* grant-probability estimate, `"Grant chance: 71% (SCOTUSGate grant model, December 11, 2026)"`; not opened, set aside completely, and disclosed in `flags.json` under `forecast-exposure`).
2. `mcp_websearch_web_search(query='"26-142" "Carroll" "Supreme Court" December 2026', max_results=5)`
   - **Result**: Returned 5 pre-grant case-tracker summaries (`techhex.press`, `supremecourtcasetracker.com`) documenting the parallel filings in Nos. 26-141 and 26-142; no post-grant merits commentary or separate grant-order text had been indexed yet.
