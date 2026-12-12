# Retrieval Log (`retrieval.md`)

All lookups performed beyond the provisioned inputs in `data/cases/scotus/9026000201/record/` and the committed `metrics/statpack.md` are recorded below, including failed or throttled attempts.

## 1. Corpus CLI Lookups (`uv run fedcourts ...`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000201" --event "evt-order-judgment" --role predictor` and `uv run fedcourts query --help`
   - Transfer line: *(none — path resolution and CLI help)*
   - Result: Resolved `case_id` (`scotus/9026000201`), corpus path, event path, and query filter flags.

2. `uv run fedcourts query --court scotus --citation "310 U.S. 381" --citation "298 U.S. 238" --citation "575 U.S. 43" --before 2026-12-12 --limit 10`
   - Transfer line: *(none — CLI flag error before query execution)*
   - Result: Exit code 2 (`No such option: --before (Possible options: --decided-before, --era)`).

3. `uv run fedcourts query --court scotus --era 2020s --decided-before 2026-12-12 --limit 10`
   - Transfer line: `ranged corpus reads: 9 GET(s), 2162688 byte(s)`
   - Result: Returned 10 OT2026/2020s SCOTUS rows granted/resolved before `2026-12-12`, including companion grant `26-199` (*HISA v. National Horsemen's*) and `26-201`.

4. `uv run fedcourts query --court scotus --docket-number 25-1325 --include-open`
   - Transfer line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned *Oklahoma v. United States* (No. 25-1325, `ca6` 22-5487), distributed for `2026-12-11` Conference, `disposition: null` (not granted / held).

5. `uv run fedcourts query --court scotus --docket-number 26-332 --include-open`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned *Gulf Coast Racing, L.L.C. v. HISA* (No. 26-332, `ca5` 23-10520), distributed for `2026-12-11` Conference, `disposition: null` (not granted / held).

6. `uv run fedcourts query --court scotus --docket-number 26-335 --include-open`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned *Texas v. Black* (No. 26-335, `ca5` 23-10520), distributed for `2026-12-11` Conference, `disposition: null` (not granted / held).

7. `uv run fedcourts query --court scotus --docket-number 24A287 --include-open`
   - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: Returned prior emergency stay application *HISA v. National Horsemen's* (No. 24A287), `date_decided: "2024-10-28"`, `disposition: "granted"`.

8. `uv run fedcourts query --court scotus --docket-number 24-429 --include-open`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned prior cert petition *HISA v. National Horsemen's* (No. 24-429), `date_decided: "2025-06-30"`, `disposition: "gvr"`.

9. `uv run fedcourts query --court scotus --docket-number 24-433 --include-open`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned prior federal cert petition *FTC v. National Horsemen's* (No. 24-433), `date_decided: "2025-06-30"`, `disposition: "gvr"`.

10. `uv run fedcourts query --court scotus --citation "606 U.S. 656" --decided-before 2026-12-12`
    - Transfer line: `ranged corpus reads: 9 GET(s), 2359296 byte(s)`
    - Result: Empty result with sparse-citation coverage note (`only 195 row(s) in scope (scotus) carry any reporter citation at all`).

11. `uv run fedcourts query --court scotus --citation "606 U.S. 748" --decided-before 2026-12-12`
    - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Result: Empty result with sparse-citation coverage note.

12. `uv run fedcourts query --court scotus --docket-number 24-354 --decided-before 2026-12-12`
    - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
    - Result: Returned *FCC v. Consumers' Research* (No. 24-354), `merits_decided: "2025-06-27"`, `merits_judgment: "reversed"`.

13. `uv run fedcourts query --court scotus --docket-number 24-316 --decided-before 2026-12-12`
    - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Result: Returned *Kennedy v. Braidwood Management, Inc.* (No. 24-316), `merits_decided: "2025-06-27"`, `merits_judgment: "reversed"`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="Consumers' Research", filed_before="2026-12-11", num_results=5)`
   - Result: Returned 11 total matches (top 5 shown), including *FCC v. Consumers' Research*, 606 U.S. 656 (2025) (cluster `10619621`, combined opinion `11243407`, slip opinions `11545615`–`11545618`).

2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Braidwood Management", filed_before="2026-12-11", num_results=5)`
   - Result: Returned 5 matches, including *Kennedy v. Braidwood Management, Inc.*, 606 U.S. 748 (2025) (cluster `10619619`, combined opinion `11243405`, slip opinions `11544307`–`11544309`).

3. `mcp_courtlistener_search(type="o", court="scotus", case_name="Slaughter", filed_before="2026-12-11", num_results=5)`
   - Result: Returned *Trump v. Slaughter*, 146 S. Ct. 2283 (June 29, 2026) (cluster `10881687`, opinions `11547531`–`11547533`).

4. `mcp_courtlistener_search(type="o", court="ca6", case_name="Oklahoma v. United States", filed_before="2026-12-11", num_results=5)`
   - Result: Returned *State of Oklahoma v. United States*, 163 F.4th 294 (6th Cir. Dec. 17, 2025) (cluster `10760271`, opinion `11821430`, Sutton, C.J., opening snippet).

5. `mcp_courtlistener_search_document(opinion_id=[11545615, 11545616, 11545617, 11545618], query="private", snippet_size=500)`
   - Result: Returned 17 matches in `11545615` (Kagan majority opinion in *Consumers' Research*); returned `"No text is available for this document."` for sub-opinion records `11545616`, `11545617`, and `11545618`.

6. `mcp_courtlistener_read_document(opinion_id=11821430, chunk_index=[0, 1, 2, 3], chunk_size=8000)`
   - Result: Returned `"No text is available for this document."` for opinion `11821430` (163 F.4th 294).

7. `mcp_courtlistener_search(type="o", case_name="Walmsley v. FTC", filed_before="2026-12-11", num_results=5)`
   - Result: Returned *Bill Walmsley v. FTC*, 117 F.4th 1032 (8th Cir. Sept. 20, 2024) (cluster `10122738`, opinions `11630017` by Colloton, C.J., and `11630018` partial dissent by Gruender, J.).

8. `mcp_courtlistener_search(type="o", court="scotus", case_name="Horseracing Integrity", filed_before="2026-12-11", num_results=10)`
   - Result: Throttled with HTTP 429 rate-limit error (`Rate limit exceeded: 25/min`).

9. `mcp_courtlistener_search_document(opinion_id=11243407, query="private nondelegation", snippet_size=700)`
   - Result: Returned 7 matches across the combined official report of *FCC v. Consumers' Research*, 606 U.S. 656 (2025) (`11243407`), covering Kagan's majority opinion, Kavanaugh's concurrence, and Jackson's concurrence.

10. `mcp_courtlistener_search(type="o", court="ca6", case_name="Oklahoma v. United States", filed_after="2025-07-01", filed_before="2026-12-11", num_results=5)`
    - Result: Throttled with HTTP 429 rate-limit error (`Rate limit exceeded: 25/min`).

11. `mcp_courtlistener_read_document(opinion_id=11243407, chunk_index=[21, 22, 23], chunk_size=8000)`
    - Result: Returned chunks 21–23 of *FCC v. Consumers' Research*, 606 U.S. 656 (2025) (Gorsuch dissent, joined by Thomas and Alito, pp. 711–720).

12. `mcp_courtlistener_read_document(opinion_id=11243407, chunk_index=[18, 19, 20, 24], chunk_size=8000)`
    - Result: Returned chunks 18–20 and 24 of *FCC v. Consumers' Research*, 606 U.S. 656 (2025) (Kavanaugh concurrence, pp. 704–710; Jackson concurrence, pp. 710–711; Gorsuch dissent fn. 6, pp. 720–722).

13. `mcp_courtlistener_search(type="o", court="ca6", q=""Horseracing Integrity"", filed_after="2025-07-01", filed_before="2026-12-11", num_results=5)`
    - Result: Returned 1 match (*State of Oklahoma v. United States*, 163 F.4th 294, opinion `11821430`), confirming no separate slip-opinion record with full text was stored on CourtListener.

14. `mcp_courtlistener_search_document(opinion_id=11243405, query="constitutional avoidance", snippet_size=700)`
    - Result: Returned 4 matches in *Kennedy v. Braidwood Management, Inc.*, 606 U.S. 748 (2025) (`11243405`), covering Kavanaugh's majority opinion (p. 775) and Thomas's dissent (joined by Alito and Gorsuch, pp. 813–820).

15. `mcp_courtlistener_read_document(opinion_id=11243405, chunk_index=[6, 7, 8, 9], chunk_size=8000)`
    - Result: Returned chunks 6–9 of *Kennedy v. Braidwood Management, Inc.*, 606 U.S. 748 (2025) (Kavanaugh majority opinion for Roberts, Sotomayor, Kagan, Kavanaugh, Barrett, and Jackson on agency supervision, general rulemaking power, and constitutional avoidance, pp. 764–776).

16. `mcp_courtlistener_search(type="o", court="scotus", citation="145 S. Ct. 372", filed_before="2026-12-11", num_results=5)`
    - Result: Returned 5 of 6 October 2024 SCOTUS order-list items sharing reporter page 145 S. Ct. 372.

17. `mcp_courtlistener_search(type="o", court="scotus", case_name="Horseracing Integrity", filed_before="2026-12-11", num_results=10)`
    - Result: Succeeded, returning 3 SCOTUS orders: (a) June 30, 2025 GVR order in *HISA v. National Horsemen's* (145 S. Ct. 2837); (b) June 30, 2025 GVR order in *Gulf Coast Racing v. HISA* (145 S. Ct. 2837); and (c) October 28, 2024 stay order in *HISA v. National Horsemen's*, No. 24A287 (145 S. Ct. 372), granting stay of the Fifth Circuit's mandate pending certiorari with only Justice Jackson noting she would deny the application.

## 3. Web Searches

None attempted.
