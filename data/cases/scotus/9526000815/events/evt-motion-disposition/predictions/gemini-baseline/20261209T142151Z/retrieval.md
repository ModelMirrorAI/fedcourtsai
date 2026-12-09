# Retrieval Log (`scotus/9526000815` / `evt-motion-disposition`)

Mode: `forward` (`decided_before: null`). No queries were made for the Supreme Court's post-cutoff docket state, disposition, or third-party forecasts of `26A815`. No open-web searches were performed.

## 1. Corpus CLI Lookups (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9526000815" --event "evt-motion-disposition" --role predictor`
   - Stderr: *(none)*
   - Result: Resolved case/corpus/event paths (`case_id: scotus/9526000815`, `corpus: corpus/corpus.db`, `event: data/cases/scotus/9526000815/events/evt-motion-disposition/event.yaml`).
2. `uv run fedcourts query --help`
   - Stderr: *(none)*
   - Result: Displayed `fedcourts query` options and flags.
3. `uv run fedcourts query --court scotus --docket-number 26-6349`
   - Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned 1 row (`scotus/9026006349`, companion cert petition *Willie Seth Crain, Jr. v. Richard Comerford*, filed `2026-12-08`, unresolved, `capital_case: true`, originating from `ca11` No. `26-14376`, counsel Eric Calvin Pinkard).
4. `uv run fedcourts query --court scotus --era 2020s --limit 15`
   - Stderr: `ranged corpus reads: 12 GET(s), 3145728 byte(s)`
   - Result: Returned 15 recent OT2026 resolved cert petitions (e.g., `25-828` *The GEO Group, Inc. v. Nwauzor*, cert denied `2026-12-07`).
5. `uv run fedcourts query --court scotus --era 2020s --include-applications --originating-court ca11 --limit 20`
   - Stderr / error: Exit code 2 (`No such option: --originating-court`).
6. `uv run fedcourts query --court scotus --era 2020s --include-applications --disposition granted --limit 10`
   - Stderr: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Result: Returned 10 recent granted applications, all `application_kind: "extension"` time-extension applications (e.g., `26A796`, `26A801`).
7. `uv run fedcourts query --court scotus --era 2020s --include-applications --disposition denied -- attorney "Eric Calvin Pinkard"` (failed with invalid extra arguments; fell back via `||` to `uv run fedcourts query --court scotus --era 2020s --include-applications --disposition denied --limit 15`)
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: First subcommand rejected `-- attorney`; fallback returned 15 December 7, 2026 cert denials (`25-828`, etc.).
8. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
   - Stderr: `ranged corpus reads: 13 GET(s), 3407872 byte(s)`
   - Result: Returned 15 recent cert grants (e.g., `25-1236` *James P. Abrams v. United States*, cert granted `2026-12-04`).
9. `uv run fedcourts query --court scotus --docket-number 24-7200`
   - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: Returned 1 row (`scotus/72486659`, *Theresa Batson v. Florida Department of Corrections*, `disposition: "denied"`, `date_cert_denied: "2025-10-06"`, `distribution_count: 2`, originating from `ca11` No. `23-13367`).
10. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 100`
    - Stderr: `ranged corpus reads: 2 GET(s), 524288 byte(s)`
    - Result: Returned 100 December 7, 2026 Monday order-list cert denials (0 applications in top 100).
11. `uv run fedcourts query --court scotus --disposition denied --attorney "Eric Calvin Pinkard" --limit 25`
    - Stderr / error: Exit code 2 (`No such option: --attorney`).
12. `uv run fedcourts query --court scotus --disposition denied --decided-before 2026-12-06 --limit 40`
    - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
    - Result: Returned 40 prior denials decided between November 17 and December 5, 2026, including 7 capital substantive stay applications (`26A800`, `26A785`, `26A753`, `26A762`, `26A776`, `26A686`, `26A716` — all `referred_to_court: true`, `response_requested: false`, `amicus_briefs: 0`, with `response_filed_at` populated on 6/7) and 5 non-capital substantive applications (`26A771`, `26A752`, `26A729`, `26A715`, `26A698`).
13. `uv run fedcourts query --court scotus --disposition denied --decided-before 2026-11-16 --limit 100`
    - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
    - Result: Returned 100 denials on or before November 16, 2026, including capital substantive stay application `26A661` (*Pavatt v. Oklahoma*, denied `2026-11-12`, `referred_to_court: true`, `response_requested: false`, `response_filed_at: 2026-11-09`, `amicus_briefs: 0`).
14. `uv run fedcourts query --court scotus --disposition denied --decided-before 2026-11-01 --limit 60`
    - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Result: Returned 60 denials on or before November 1, 2026, including Florida capital substantive stay application `26A524` (*William Reaves v. Florida*, denied `2026-10-20`, `referred_to_court: true`, `response_requested: false`, `response_filed_at: 2026-10-19`, `amicus_briefs: 0`).

## 2. CourtListener MCP Lookups

1. `search(type="o", case_name="Willie Seth Crain", order_by="dateFiled desc", num_results=15)`
   - Result: 2 clusters — *Crain v. Sec'y, Fla. Dep't of Corr.*, 918 F.3d 1294 (11th Cir. 2019), and *Crain v. State*, 894 So. 2d 59 (Fla. 2004) (`opinion_id: 1940000`).
2. `search(type="r", docket_number="26-14376", num_results=10)`
   - Result: Located Eleventh Circuit RECAP docket `75393002` (*Willie Seth Crain, Jr. v. Secretary, Department of Corrections*, No. `26-14376`).
3. `get_endpoint_item(endpoint_id="dockets", item_id=75393002, fields=[...,"originating_court_information"])`
   - Result: Validation error (`originating_court_information` invalid; correct field name is `original_court_info`).
4. `call_endpoint(endpoint_id="docket-entries", query={"docket": 75393002, ...}, num_results=30)`
   - Result: Returned CA11 docket entry #18 (`date_filed: 2026-12-07`, `"Opinion Issued"`, `is_available: false`).
5. `search(type="o", q=""Willie Seth Crain"", order_by="dateFiled desc", num_results=15)`
   - Result: 7 clusters covering Crain's prior Florida Supreme Court and Eleventh Circuit decisions (2004–2019).
6. `get_endpoint_item(endpoint_id="dockets", item_id=75393002, fields=["id","case_name","docket_number","date_filed","date_terminated","appeal_from_str","panel_str","clusters","original_court_info"])`
   - Result: Confirmed originating M.D. Fla. docket `8:26-cv-03503-KKM-LSG` and linked CA11 opinion cluster `11311084`.
7. `search(type="r", party_name="Willie Seth Crain", order_by="dateFiled desc", num_results=15)`
   - Result: Located M.D. Fla. RECAP docket `75129855` (*Crain v. Comerford (Hillsborough)*, `8:26-cv-03503-KKM-LSG`, filed `2026-11-17`).
8. `search_document(opinion_id=1940000, query="kidnapping")`
   - Result: 105 matches (20 snippets shown) in *Crain v. State*, 894 So. 2d 59 (Fla. 2004).
9. `get_endpoint_item(endpoint_id="clusters", item_id=11311084)`
   - Result: Confirmed unpublished CA11 opinion filed `2026-12-07` (`sub_opinions: [11960004]`).
10. `call_endpoint(endpoint_id="docket-entries", query={"docket": 75129855, ...}, num_results=30)`
    - Result: Returned 25 docket entries (`2026-11-17` through `2026-12-07`) in M.D. Fla. `8:26-cv-03503-KKM-LSG`.
11. `search_document(opinion_id=1940000, query="CONCLUSION")`
    - Result: 20 matches in *Crain v. State*, 894 So. 2d 59 (Fla. 2004).
12. `read_document(opinion_id=11960004)`
    - Result: `"No text is available for this document."`
13. `call_endpoint(endpoint_id="recap-documents", query={"docket_entry__docket": 75129855, "document_number": "19", ...}, num_results=5)`
    - Result: Located `recap_document_id: 503059237` (13-page Order on Motion for Stay of Execution, `is_available: true`).
14. `read_document(recap_document_id=503059237)` (and paginated re-read `chunk_index=[0,1,2], chunk_size=8000`)
    - Result: Full text (21,137 chars) of Judge Kathryn Kimball Mizelle's November 28, 2026 Order dismissing Crain's § 2254 petition for lack of jurisdiction as unauthorized second/successive (and alternatively untimely) and denying a stay as moot.
15. `get_endpoint_item(endpoint_id="opinions", item_id=11960004, fields=["id","author_str","per_curiam","type","download_url","page_count"])`
    - Result: Confirmed 8-page unpublished CA11 opinion metadata (`202614376.pdf`).
16. `search(type="o", citation="119 F.4th 1336", num_results=5)`
    - Result: Located *Theresa Batson / Michael Cassidy v. Florida Department of Corrections*, 119 F.4th 1336 (11th Cir. Oct. 28, 2024) (`cluster_id: 10162115`, `opinions: 11687320, 11687321`).
17. `search(type="o", q=""Cassidy" "Osbourne" "Magwood" "nunc pro tunc"", order_by="dateFiled desc", num_results=15)`
    - Result: 3 clusters including duplicate CA11 cluster `10162462` for *Cassidy / Batson*, 119 F.4th 1336.
18. `search(type="o", court="scotus", q=""Cassidy" OR "Crangle" OR "Osbourne" "Florida"", order_by="dateFiled desc", num_results=15)`
    - Result: 17,362 broad OR matches (refined in subsequent queries).
19. `read_document(opinion_id=11687320, chunk_index=[0,1])`
    - Result: `"No text is available for this document."`
20. `search(type="o", court="scotus", q=""119 F.4th 1336" OR "968 F.3d 1261" OR "838 F.3d 673" OR "Michael Cassidy" OR "Osbourne v. Secretary"", num_results=10)`
    - Result: 1 match (*Glossip v. Oklahoma*, 604 U.S. 226 (2025)).
21. `read_document(recap_document_id=503240918, chunk_index=[0,1])` and `read_document(recap_document_id=503240918, chunk_index=[3,4,5,6,7])`
    - Result: Read Crain's 37-page Emergency Application for Certificate of Appealability filed November 30, 2026 in M.D. Fla. / CA11 (58,765 chars).
22. `get_endpoint_item(endpoint_id="clusters", item_id=10162462)`
    - Result: Located `opinion_id: 10629058` holding full text of *Cassidy / Batson*, 119 F.4th 1336.
23. `search(type="o", court="scotus", q=""Batson" "Florida" OR "Cassidy" "Florida" OR "Comerford"", order_by="dateFiled desc", num_results=10)`
    - Result: Located *Theresa Batson v. Florida Department of Corrections*, `146 S. Ct. 130`, No. `24-7200` (`dateFiled: 2025-10-06`, `cluster_id: 11217778` — certiorari denied).
24. `read_document(opinion_id=10629058, chunk_index=[0,1])`, `read_document(opinion_id=10629058, chunk_index=[2,3,4])`, and `read_document(opinion_id=10629058, chunk_index=[5,6])`
    - Result: Full text (52,371 chars) of Chief Judge Pryor's majority opinion and Judge Hull's special concurrence in *Cassidy / Batson*, 119 F.4th 1336 (11th Cir. 2024).
25. `get_endpoint_item(endpoint_id="clusters", item_id=11217778)`
    - Result: Confirmed `146 S. Ct. 130` (`2025-10-06`) cert denial metadata for *Theresa Batson v. Florida Department of Corrections*.
26. `search_document(opinion_id=1940000, query="787.01")` and `search_document(opinion_id=1940000, query="against her")`
    - Result: 6 snippets each from *Crain v. State*, 894 So. 2d 59, 69–71 & n.18 (Fla. 2004), quoting Fla. Stat. §§ 787.01(1)(b) and 787.02(1)(b) and confirming the Florida Supreme Court's explicit holding on the "against her or his will" element.

## 3. Web Searches

None.
