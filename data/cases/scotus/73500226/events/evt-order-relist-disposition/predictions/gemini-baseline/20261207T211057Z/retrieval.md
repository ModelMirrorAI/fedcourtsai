# Retrieval Log

All external and corpus lookups attempted beyond the provisioned inputs (`record/context.json`, `record/snapshots/2026-12-07.json`, `record/documents/*`, and `metrics/statpack.md`):

## 1. Corpus Lookups (`fedcourts query`)

1. **Command:** `uv run fedcourts query --court scotus --docket-number 26-199`
   - **Stderr:** `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - **Result:** Returned open SCOTUS docket `26-199` (*Horseracing Integrity and Safety Authority, Incorporated, et al. v. National Horsemen's Benevolent and Protective Association, et al.*), filed `2026-08-17`, originating court `ca5`, `distributed_for_conference: "2026-12-11"`, `distribution_count: 2`, `disposition: null`.

2. **Command:** `uv run fedcourts query --court scotus --docket-number 26-201`
   - **Stderr:** `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - **Result:** Returned open SCOTUS docket `26-201` (*Federal Trade Commission, et al. v. National Horsemen's Benevolent and Protective Association, et al.*), filed `2026-08-17`, originating court `ca5`, `distributed_for_conference: "2026-12-11"`, `distribution_count: 2`, `disposition: null`.

3. **Command (failed CLI flag attempt):** `uv run fedcourts query --court scotus --party "Horseracing" --include-open --limit 20`
   - **Stderr / Error:** `Error: No such option: --party` (CLI takes structured filter flags only, no `--party` option).

4. **Command:** `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5`
   - **Stderr:** `ranged corpus reads: 35 GET(s), 9109504 byte(s)`
   - **Result:** Returned 5 recent 2020s granted SCOTUS certiorari dockets (e.g., `25-1236`, *James P. Abrams v. United States*, `distribution_count: 3`, `date_cert_granted: "2026-12-04"`).

5. **Command:** `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 5`
   - **Stderr:** `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - **Result:** Returned 5 recent 2020s SCOTUS GVR dockets.

6. **Commands:**
   - `uv run fedcourts query --court scotus --docket-number 26-332` (`ranged corpus reads: 0 GET(s), 0 byte(s)`)
   - `uv run fedcourts query --court scotus --docket-number 26-335` (`ranged corpus reads: 0 GET(s), 0 byte(s)`)
   - `uv run fedcourts query --court scotus --docket-number 26-430` (`ranged corpus reads: 0 GET(s), 0 byte(s)`)
   - *(Re-read alongside `26-199` and `26-201` in a field-filtering loop, each printing `ranged corpus reads: 0 GET(s), 0 byte(s)`)*
   - **Result:** Confirmed all three Fifth Circuit cross-petitions (`26-332` *Gulf Coast Racing v. HISA*, filed `2026-09-11`; `26-335` *Texas v. Black*, filed `2026-09-14`; `26-430` *NHBPA v. HISA*, filed `2026-09-30`) are open, have `distribution_count: 2`, and are distributed for `2026-12-11`.

7. **Command:** `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 15`
   - **Stderr:** `ranged corpus reads: 6 GET(s), 1572864 byte(s)`
   - **Result:** Returned 15 recent SCOTUS GVR dockets, showing held petitions (`25-442`, `25-901`, `25-918`) receive an additional post-hold cleanup conference distribution (`distribution_count` of 2 or 3).

8. **Commands:**
   - `uv run fedcourts query --court scotus --docket-number 23-402` (`ranged corpus reads: 1 GET(s), 262144 byte(s)`)
   - `uv run fedcourts query --court scotus --docket-number 24-429` (`ranged corpus reads: 1 GET(s), 262144 byte(s)`)
   - `uv run fedcourts query --court scotus --docket-number 24-433` (`ranged corpus reads: 0 GET(s), 0 byte(s)`)
   - **Result:** Confirmed the prior-round HISA certiorari dockets (`23-402` *Oklahoma v. United States*; `24-429` *FTC v. NHBPA*; `24-433` *HISA v. NHBPA*), verifying that `24-429` and `24-433` (held for *FCC v. Consumers' Research*) were redistributed for the `2025-06-26` cleanup conference (`distribution_count: 3`) before their GVR orders.

## 2. CourtListener MCP Calls

1. **`mcp_courtlistener_search`:** `{"type": "o", "court": "ca5", "case_name": "National Horsemen's Benevolent", "filed_after": "2025-07-01", "num_results": 5, "fields": ["caseName", "citation", "dateFiled", "cluster_id", "opinions", "docketNumber"]}`
   - **Result:** Failed with `Rate limit exceeded: HTTP 429: {'detail': 'Request was throttled. Rate limit exceeded: 1400/day. Expected available in 5384 seconds.'}`

2. **`mcp_courtlistener_search`:** `{"type": "o", "court": "ca8", "case_name": "Walmsley", "filed_after": "2025-07-01", "num_results": 5, "fields": ["caseName", "citation", "dateFiled", "cluster_id", "opinions", "docketNumber"]}`
   - **Result:** Failed with `Rate limit exceeded: HTTP 429: {'detail': 'Request was throttled. Rate limit exceeded: 1400/day. Expected available in 5324 seconds.'}`

## 3. Web Searches (`mcp_websearch_web_search`)

1. **Query:** `"26-199" "26-201" "Horseracing Integrity"` (`max_results: 5`)
   - **Result:** Returned snippets from (a) `supremecourt.gov` PDF of Gulf Coast Racing Plaintiffs' Consolidated Brief in Response in Nos. 26-199 & 26-201 (Sept. 16, 2026), noting Gulf Coast's cross-petition on the Appointments Clause; (b) Earthjustice Bulletin of Developments in Environmental and Administrative Law listing the full six-petition HISA cluster (`25-1325`, `26-199`, `26-201`, `26-332`, `26-335`, `26-430`); (c) a `supremecourtcasetracker.com/cases/26-199/...` case-summary snippet stating only that `26-199` was pending awaiting an order (no forecast or odds; not opened or queried further, disclosed in `flags.json`); and (d) HISA's August 10, 2026 petition PDF on `supremecourt.gov`.

2. **Query:** `"Walmsley" "Federal Trade Commission" "Horseracing" 2026` (`max_results: 5`)
   - **Result:** Returned only references to the Eighth Circuit's pre-remand decision (`117 F.4th 1032 (8th Cir. 2024)`) and 2025 GVR order, confirming no post-remand Eighth Circuit decision had been published.

3. **Query:** `"26-332" "26-335" "26-430" "Horseracing"` (`max_results: 5`)
   - **Result:** Returned snippets from `supremecourt.gov` PDFs of HISA's and the Solicitor General's consolidated Briefs in Opposition in Nos. 26-332, 26-335, and 26-430 (Oct. 13, 2026), opposing the Appointments Clause and rulemaking cross-petitions while urging certiorari solely on Nos. 26-199 and 26-201.

4. **Query:** `site:supremecourt.gov "26-199" "25-1325"` (`max_results: 5`)
   - **Result:** Returned snippets from `supremecourt.gov` PDFs of HISA's Reply Brief in No. 26-199 (Sept. 30, 2026) and the Solicitor General's Reply Brief in No. 26-201 (Sept. 30, 2026), where both directly answered Oklahoma's Rule 41(a) finality argument from No. 25-1325 (explaining that Gulf Coast had abandoned the unadjudicated claims with prejudice in the district court) and urged the Court to grant and consolidate Nos. 26-199 and 26-201, deny Nos. 26-332 and 26-335, and hold No. 25-1325.
