# Retrieval Log — `scotus/9026000538` / `evt-petition-disposition` (`gemini-baseline`, `20261217T010626Z`)

All external and corpus lookups remained strictly focused on general legal context, base rates, and precedent; no lookup queried for this case's own disposition, docket number (`26-538` / `2026SA13` / `2025CA1785`), or parties (`Samuel Collin Robinson` / `Katherine Lyman Freeman`).

## 1. `fedcourts` CLI & Local Committed Base-Rate Inspection

1. `uv run fedcourts paths --court "scotus" --docket "9026000538" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Returned resolved repo-relative paths (`case_id: scotus/9026000538`, `event: data/cases/scotus/9026000538/events/evt-petition-disposition/event.yaml`) and `fedcourts query` CLI usage flags. No ranged corpus reads.
2. `uv run fedcourts query --court scotus --citation "602 U.S. 680" --limit 15`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned, with CLI note explaining that `--citation` filters on a case's own parallel reporter citations rather than a citing-cases graph.
3. `uv run fedcourts query --court scotus --era 2020s --limit 10`
   - Stderr: `ranged corpus reads: 8 GET(s), 2097152 byte(s)`
   - Result: Returned 10 recent OT2026 resolved SCOTUS docket rows (`26-96`, `26-109`, `26-116`, `26-142`, `26-452`, `26A458`, `25-1360`, `26-8`, `26-19`, `26-97`) for context on current OT2026 cert and Second Amendment docket activity (including `26-452`, *Davenport v. Ass'n of New Jersey Rifle & Pistol Clubs*, granted Dec. 16, 2026 on a distinct Second Amendment issue).
4. Local read-only Python inspection of committed `metrics/statpack.json`, `record/context.json`, and `fedcourtsai.pipeline.claims` / `base_rates` / `justices`:
   - Verified exact statpack cuts (`Supreme Court of Colorado`: 65 resolved, 95.38% denied, 3.08% granted, 1.54% dismissed; `Court of Appeals of Colorado`: 133 resolved, 96.99% denied; `baseline` band: 11,232 resolved, 97.33% denied, 0.81% granted, 0.60% GVR; 0 relists: 10,874 resolved, 96.87% denied), 10-Term `prediction_base_rate` (`0.051834`), 10-Term `summary_route_base_rate` (`0.347207`), declared `cert-v3` claim IDs, and sitting bench spellings on `2026-12-17`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", q='"922(g)(8)(C)(ii)" Rahimi', filed_after="2024-06-21", num_results=10, fields=["caseName", "court", "dateFiled", "citation", "docketNumber", "snippet"])`
   - `query_id: eb41eb66` (`count: 22`): Returned *United States v. Rahimi*, 602 U.S. 680 (2024), and post-*Rahimi* appellate opinions addressing 18 U.S.C. § 922(g)(8)(C)(ii), including *United States v. Perez-Gallan*, 125 F.4th 204 (5th Cir. 2024); *United States v. Gordon*, 137 F.4th 1153 (10th Cir. 2025); *United States v. VanDyke*, 157 F.4th 1082 (9th Cir. 2025); *State v. Merriweather*, 2024-Ohio-2945; and *State v. Cole* (Iowa 2025).
2. `mcp_courtlistener_search(type="o", court="scotus", q='"922(g)(8)" OR ("protection order" AND Rahimi)', filed_after="2024-06-22", num_results=10, fields=["caseName", "dateFiled", "citation", "docketNumber", "opinions"])`
   - `query_id: cb1be83d` (`count: 1`): Returned *Wolford v. Lopez*, 146 S. Ct. 2032 (2026) (Second Amendment sensitive-places decision), confirming no intervening SCOTUS opinion on § 922(g)(8) or protection-order firearm relinquishment since *Rahimi*.
3. `mcp_courtlistener_search(type="o", court=["colo", "coloctapp"], q='"13-14-104.5" AND ("13-14-105.5" OR "moot" OR "temporary protection order")', filed_after="2020-01-01", num_results=10, fields=["caseName", "court", "dateFiled", "citation", "docketNumber"])`
   - `query_id: 66c7f3ff` (`count: 1`): Returned *In re Marriage of Wiggs*, 566 P.3d 1032, 2025 COA 10 (Colo. App. Jan. 30, 2025).
4. `mcp_courtlistener_search(type="o", court=["coloctapp"], q='"566 P.3d 1032" OR "In re Marriage of Wiggs"', num_results=2, fields=["caseName", "citation", "dateFiled", "opinions"])`
   - `query_id: e6cdfa58` (`count: 2`): Located `opinion_id: 11967678` for *In re Marriage of Wiggs*.
5. `mcp_courtlistener_read_document(opinion_id=11967678, chunk_index=0, chunk_size=6000)`
   - Read opening paragraphs of *In re Marriage of Wiggs*, 2025 COA 10, holding that a permanent protection order (PPO) entered in an ongoing dissolution proceeding is a final, appealable order.
6. `mcp_courtlistener_search(type="o", citation="137 F.4th 1153", num_results=2, fields=["caseName", "citation", "dateFiled", "opinions"])`
   - `query_id: 3fca4107` (`count: 2`): Located `opinion_id: 11632136` for *United States v. Gordon*, 137 F.4th 1153 (10th Cir. 2025).
7. `mcp_courtlistener_search(type="o", citation="125 F.4th 204", num_results=2, fields=["caseName", "citation", "dateFiled", "opinions"])`
   - `query_id: 74cb9e80` (`count: 1`): Located `opinion_id: 11567810` for *United States v. Perez-Gallan*, 125 F.4th 204 (5th Cir. 2024).
8. `mcp_courtlistener_read_document(opinion_id=11967678, chunk_index=1, chunk_size=6000)`
   - Read *In re Marriage of Wiggs*, 2025 COA 10, ¶¶ 9–10 on appellate finality rules in Colorado domestic-relations proceedings.
9. `mcp_courtlistener_read_document(opinion_id=11632136, chunk_index=0, chunk_size=4000)`
   - Read *United States v. Gordon*, 137 F.4th 1153 (10th Cir. 2025) (Hartz, J.), holding 18 U.S.C. § 922(g)(8)(C)(ii) facially constitutional under the Second Amendment post-*Rahimi*.
10. `mcp_courtlistener_read_document(opinion_id=11567810, chunk_index=0, chunk_size=4000)`
    - Read *United States v. Perez-Gallan*, 125 F.4th 204 (5th Cir. 2024) (Smith, J.), holding 18 U.S.C. § 922(g)(8)(C)(ii) facially constitutional on GVR remand post-*Rahimi*.
11. `mcp_courtlistener_read_document(opinion_id=11967678, chunk_index=2, chunk_size=4000)`
    - Read *In re Marriage of Wiggs*, 2025 COA 10, ¶ 11 on final orders terminating discrete embedded proceedings.
12. `mcp_courtlistener_search(type="o", citation="157 F.4th 1082", num_results=2, fields=["caseName", "citation", "dateFiled", "opinions"])`
    - `query_id: e4c35441` (`count: 1`): Located `opinion_id: 11620494` for *United States v. VanDyke*, 157 F.4th 1082 (9th Cir. 2025).
13. `mcp_courtlistener_read_document(opinion_id=11967678, chunk_index=3, chunk_size=4000)`
    - Read *In re Marriage of Wiggs*, 2025 COA 10, ¶¶ 15–18 (citing *Martin v. Arapahoe County Court*, 2016 COA 154, ¶¶ 22–23, 405 P.3d 356, distinguishing final appealable permanent protection orders from non-final temporary protection orders).
14. `mcp_courtlistener_read_document(opinion_id=11620494, chunk_index=0, chunk_size=4000)`
    - Read *United States v. VanDyke*, 157 F.4th 1082 (9th Cir. 2025) (McKeown, J.), reversing dismissal of indictment and upholding 18 U.S.C. § 922(g)(8)(C)(ii) as applied post-*Rahimi*.

## 3. Open-Web Searches

- None (`0` calls to `websearch` or engine web search).
