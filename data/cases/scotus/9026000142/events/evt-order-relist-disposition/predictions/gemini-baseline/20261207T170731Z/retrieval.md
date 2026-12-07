# Retrieval Log

All lookups performed beyond the provisioned files in `data/cases/scotus/9026000142/record/`, `data/cases/scotus/9026000142/events/evt-order-relist-disposition/event.yaml`, `schemas/`, and `metrics/`:

## 1. Local CLI & Corpus Queries (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000142" --event "evt-order-relist-disposition" --role predictor` (chained with `uv run fedcourts query --help`)
   - **Stderr:** none
   - **Result:** Confirmed predictor paths (`case_id scotus/9026000142`, `corpus/corpus.db`, `event.yaml`), confirmed `DECIDED_BEFORE` unset (`mode: "forward"`), and displayed `fedcourts query` options.
2. `uv run fedcourts query --court scotus --stage cert --text "Westfall Act 2679 scope of office certification substitution" --limit 10`
   - **Stderr / Error:** Refused by CLI (`No such option: --stage`; printed full `fedcourts query` structured-flag help text).
3. `uv run fedcourts query --court scotus --stage cert --party "United States" --limit 20`
   - **Stderr / Error:** Refused by CLI (`No such option: --stage`, executed in parallel with call #2 before seeing flag schema).
4. `uv run fedcourts query --court scotus --docket-number 25-573 --full && uv run fedcourts query --court scotus --docket-number 26-141 --include-open --full`
   - **Stderr:** `ranged corpus reads: 21 GET(s), 5505024 byte(s)` (for `25-573`), followed by `26-141` open corpus row.
   - **Result:** Retrieved resolved prior *Donald J. Trump v. E. Jean Carroll*, No. 25-573 (*Carroll II*, `date_filed: 2025-11-13`, `distribution_count: 16`, `date_cert_denied: 2026-06-29`, `disposition: "denied"`, `has_opinion: false`, 5 amicus filers including David Boyle and 11 States) and open companion row No. 26-141.
5. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 40`
   - **Stderr:** `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - **Result:** Returned 40 recent 2020s cert denials; all matching `"United States"` rows had the United States as respondent or invited amicus (e.g., No. 25-828, *The GEO Group, Inc. v. Nwauzor*, denied 2026-12-07 after CVSG and 4 distributions).
6. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 40`
   - **Stderr:** `ranged corpus reads: 64 GET(s), 16711680 byte(s)`
   - **Result:** Returned 40 recent 2020s cert grants, including OT2026 federal-petitioner grants at `distribution_count: 2` (`26-239` *Mullin v. RAICES*, `26-204` *DOJ v. McNutt*, `25-1103` *U.S. DOGE Service*, `25-1343` *Blanche v. Ozurumba*).
7. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 40`
   - **Stderr:** `ranged corpus reads: 27 GET(s), 7012352 byte(s)`
   - **Result:** Returned 40 recent 2020s GVRs (predominantly criminal/immigration respondent-United-States GVRs and No. 26-48 *Mullin v. National TPS Alliance*).
8. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 300`
   - **Stderr:** `ranged corpus reads: 5 GET(s), 1310720 byte(s)`
   - **Result:** Filtered for United States / SG as petitioner; surfaced No. 26-210 (*Trump v. Thakur*, denied 2026-11-16 at `distribution_count: 1`) and pro se relator petition No. 26-5685.
9. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 200`
   - **Stderr:** `ranged corpus reads: 205 GET(s), 53673984 byte(s)` (captured via temp file / Python filter)
   - **Result:** Surfaced federal-petitioner GVRs across OT2023–OT2026 (including `26-48`, `25-551`, `25-430`, `23-1341`, `24-429`, `24-474`, and hold clusters around *Rahimi* and *Purdue Pharma*), typically at `distribution_count` 2 to 4 (or 9 for long holds).
10. `uv run fedcourts query --court scotus --docket-number 26-210`
    - **Stderr:** `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
    - **Result:** Inspected full metadata of denied OT2026 federal-petitioner cert petition *Donald J. Trump, President of the United States, et al. v. Neeta Thakur* (`sal-v10`, `distribution_count: 1`, `cert_amicus_briefs`: 0, denied 2026-11-16).
11. Python batch comparison invoking:
    - `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 900` -> **Refused** (`ValidationError: limit Input should be less than or equal to 500`)
    - `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 200` -> **Stderr:** `ranged corpus reads: 145 GET(s), 37945344 byte(s)`; returned 36 SG-counsel cert grants (21 with `distribution_count >= 2`).
    - `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 200` -> **Stderr:** `ranged corpus reads: 205 GET(s), 53673984 byte(s)`.
12. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 500`
    - **Stderr:** `ranged corpus reads: 34 GET(s), 8847360 byte(s)`
    - **Result:** Confirmed only 1 SG-counsel cert denial (`26-210`, `distribution_count: 1`) among the 500 most recent SCOTUS cert denials.
13. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 500`
    - **Stderr:** `ranged corpus reads: 25 GET(s), 6553600 byte(s)`
    - **Result:** Returned 0 matching SG denials because `--decided-before` applies the replay mask to tracking/disposition fields on rows inside the cutoff window.

## 2. CourtListener MCP Lookups (`courtlistener`)

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="Trump v. Carroll", filed_after="2026-01-01", fields=["caseName", "dateFiled", "docketNumber", "judge", "citation", "cluster_id", "opinions", "snippet"])`
   - **Result:** `count: 0` (`query_id: c1a12b8d`), confirming no separate dissent or statement was published on CourtListener for the June 29, 2026 certiorari denial in *Carroll II* (No. 25-573).
2. `mcp_courtlistener_search(type="o", court="scotus", q=""2679(d)" "before trial"", fields=["caseName", "dateFiled", "citation", "judge", "snippet"])`
   - **Result:** `count: 2` (`query_id: 4058cf81`): *Osborn v. Haley*, 549 U.S. 225 (2007), and *Gutierrez de Martinez v. Lamagno*, 515 U.S. 417 (1995), confirming the Court's two foundational Westfall Act certification precedents.

## 3. Web Search Lookups (`websearch`)

1. `mcp_websearch_web_search(query=""25-573" "Carroll" June 2026 Supreme Court", max_results=5)`
   - **Result:** Returned 5 news/legal-reporting summaries confirming that on June 29, 2026, the Supreme Court denied certiorari in *Trump v. Carroll*, No. 25-573 (*Carroll II*, the $5 million verdict appeal), in a one-line order without comment or any noted dissent, and denied rehearing without noted dissent on August 17, 2026. No commentary or forecasts regarding No. 26-142 or No. 26-141 appeared in the results.
