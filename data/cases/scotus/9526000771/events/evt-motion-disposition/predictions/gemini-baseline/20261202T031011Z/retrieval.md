# Retrieval Log

Mode: `forward` (`record/context.json`, `cutoff: 2026-11-26`, `cut_kind: arrival-position`, `cut_anchor_index: 0`). In keeping with the prompt rules, no query sought the Supreme Court's post-submission docket state, disposition, or third-party forecasts of `26A771`.

## 1. Corpus Lookups (`fedcourts query`)

1. `uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2026-11-25 --limit 15`
   - Transfer line: `ranged corpus reads: 44 GET(s), 11534336 byte(s)`
   - Returned: 15 resolved 2020s SCOTUS granted priors before `2026-11-25` (recent cert grants and substantive stay/injunction grants).
2. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026-11-25 --limit 15`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from warm local corpus cache in same shell step)
   - Returned: 15 resolved 2020s SCOTUS denied priors before `2026-11-25`.
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --include-applications --decided-before 2026-11-25 --limit 25`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned: 25 recent granted SCOTUS rows with `--include-applications` (dominated by recent `application_kind: "extension"` grants in `26A687`–`26A741`).
4. `uv run fedcourts query --court scotus --era 2020s --disposition denied --include-applications --decided-before 2026-11-25 --limit 25`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned: 25 recent denied SCOTUS rows including substantive applications (`26A729`, `26A686`, `26A715`, `26A716`, `26A698`), extension denials, and cert denials.
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2026-11-25 --limit 50`
   - Transfer line: `ranged corpus reads: 28 GET(s), 7340032 byte(s)`
   - Returned: 50 resolved granted SCOTUS non-extension rows before `2026-11-25`, containing 17 granted substantive applications (`26A124`–`26A560`, `25A1207`–`25A1316`), all 17 of which had `referred_to_court: true`.
6. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026-11-25 --limit 100`
   - Transfer line: `ranged corpus reads: 6 GET(s), 1572864 byte(s)`
   - Returned: 100 resolved denied SCOTUS non-extension rows before `2026-11-25`, including 5 recent denied substantive applications (`26A729`, `26A686`, `26A715`, `26A716`, `26A698`).
7. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026-11-25 --limit 100` (re-read to summarize non-capital vs. capital escalation flags)
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned: Same 100 cached rows; confirmed 0/3 non-capital denied substantive applications had `response_requested`, `referred_to_court`, or `amicus_briefs > 0`, whereas 2/2 capital denied substantive applications (`26A686`, `26A716`) had `referred_to_court: true`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="d", case_name="Rifai", num_results=15)`
   - Returned: 82 docket matches, locating Dr. Rifai's related federal dockets including `RIFAI v. THE UNITED STATES DEPARTMENT OF JUSTICE` (E.D. Pa. `5:24-cv-01242`, `docket_id: 68379750`), `United States v. RIFAI` (E.D. Pa. `5:22-cr-00390`, `docket_id: 70372553`), `United States v. Muhamad Rifai` (3d Cir. `25-3286`, `docket_id: 71942453`), `Cynthia Reddy v. Muhamad Rifai` (3d Cir. `26-1899`), and `IN RE: MUHAMAD ALY RIFAI MD` (E.D. Pa. `5:26-cv-03129`).
2. `mcp_courtlistener_search(type="o", case_name="Rifai", num_results=15)`
   - Returned: 10 unrelated state/federal opinions involving other individuals surnamed Rifai; no published appellate opinion in Dr. Muhamad Aly Rifai's proceedings.
3. `mcp_courtlistener_search(type="o", q=""1301.43" "Drug Enforcement Administration" waiver hearing", num_results=15)`
   - Returned: 0 results (exact phrase combination too narrow).
4. `mcp_courtlistener_search(type="d", court="ca3", docket_number="25-2987", num_results=5)`
   - Returned: 0 RECAP docket matches for Third Circuit docket `25-2987`.
5. `mcp_courtlistener_search(type="d", court="ca3", docket_number="26-3813", num_results=5)`
   - Returned: 0 RECAP docket matches for Third Circuit docket `26-3813`.
6. `mcp_courtlistener_search(type="o", q=""1301.43" DEA hearing", num_results=15)`
   - Returned: 3 opinions (`MD Pharmaceutical, Inc. v. DEA`, 133 F.3d 8 (D.C. Cir. 1998); `Sualeh Ashraf v. United States DEA`, 153 F.4th 1161 (11th Cir. Sept. 3, 2025), `opinion_id: 11613812`; and a district-court opinion).
7. `mcp_courtlistener_search(type="o", q=""Axon Enterprise" "Drug Enforcement Administration"", num_results=15)`
   - Returned: 1 opinion (`Soul Quest Church of Mother Earth, Inc. v. Attorney General`, 92 F.4th 953 (11th Cir. 2023) on 21 U.S.C. § 877 review channeling).
8. `mcp_courtlistener_search_document(opinion_id=11613812, query="1301.43", snippet_size=400)`
   - Returned: Error `"No text is available for this document."` on `Ashraf v. DEA` (`opinion_id: 11613812`).
9. `mcp_courtlistener_search(type="r", docket_number="5:24-cv-01242", order_by="entry_date_filed desc", num_results=15)`
   - Returned: 6 RECAP docket hits across districts sharing `24-cv-01242`, including `RIFAI v. THE UNITED STATES DEPARTMENT OF JUSTICE` (`docket_id: 68379750`).
10. `mcp_courtlistener_search(type="r", docket_number="5:22-cr-00390", order_by="entry_date_filed desc", num_results=10)`
    - Returned: RECAP entries in `United States v. RIFAI` (E.D. Pa. `5:22-cr-00390`), showing post-acquittal ancillary motions/Form SF-95 notice filings.
11. `mcp_courtlistener_search(type="o", q=""824(c)" DEA hearing waiver", num_results=15)`
    - Returned: 1 opinion (`Virtus Pharmaceuticals, LLC v. Garland`, No. 21-2308 (D.D.C. Sept. 22, 2021)).
12. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", query={"docket": 68379750, "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"], "order_by": "-entry_number"}, num_results=15)`
    - Returned: Latest 15 docket entries in `Rifai v. U.S. Department of Justice` (E.D. Pa. `5:24-cv-01242`), including Entry 36 (`2025-09-10`, Judge Jeffrey L. Schmehl's 14-page Memorandum Opinion granting DOJ's motion to dismiss, quoting the DEA ALJ's August 20, 2024 termination order and citing *NLRB v. Starbucks Corp.*, 125 F.4th 78 (3d Cir. 2024) and *McCarthy v. DEA*, 2025 WL 2028399 (3d Cir. July 21, 2025)) and Entry 38 (`2025-10-14`, Notice of Appeal to the Third Circuit).
13. `mcp_courtlistener_search(type="o", q=""Rabadi" "Drug Enforcement Administration"", num_results=10)`
    - Returned: 4 opinions, led by `Fares Rabadi v. USDEA`, 122 F.4th 371 (9th Cir. Nov. 27, 2024), denying a § 877 petition for review of a DEA registration revocation and rejecting an Article II removal challenge to DEA ALJs under *Collins v. Yellen*.
14. `mcp_courtlistener_search(type="o", q=""1301.43(c)" OR "1301.43(d)" DEA", num_results=10)`
    - Returned: Broad unquoted OR match (25,518 hits); top results included `Scottsdale Research Institute v. DEA` (1st Cir. 2022) and unrelated state cases.
15. `mcp_courtlistener_search(type="o", court="ca3", q=""McCarthy" "Drug Enforcement" "Starbucks"", num_results=10)`
    - Returned: 0 indexed opinion results (the unpublished July 21, 2025 Third Circuit disposition `2025 WL 2028399` cited in Judge Schmehl's opinion was not indexed under those terms).
16. `mcp_courtlistener_search(type="o", court="ca3", q=""Muhamad Aly Rifai" OR "25-2987" OR "26-3813"", num_results=10)`
    - Returned: 0 Third Circuit opinion results, confirming no Third Circuit merits opinion had issued in `25-2987` or `26-3813`.

## 3. Web Searches

None attempted.
