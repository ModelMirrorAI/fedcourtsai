# Retrieval Log

Cell mode: `forward` (`cutoff: null`, `decided_before: null`). All lookups beyond the provisioned `record/` directory and committed `metrics/statpack.md` are logged below, including failed CLI attempts.

## 1. Corpus Lookups (`uv run fedcourts ...`)

1. **Path & CLI help discovery:**
   - `uv run fedcourts paths --court "scotus" --docket "73281002" --event "evt-petition-disposition" --role predictor`
   - `uv run fedcourts query --help`
   - Transfer: none (metadata/help commands).

2. **Initial 2020s SCOTUS grant & precedent probe:**
   - `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`
     - Stderr: `ranged corpus reads: 39 GET(s), 10223616 byte(s)`
     - Returned 10 recent 2020s SCOTUS granted petitions (e.g., No. 26-96 *Department of the Interior v. Shoshone-Bannock Tribes*).
   - `uv run fedcourts query --court scotus --merits-judgment any --case-name "Watson" --limit 5`
     - Returned recent SCOTUS merits rows matching "Watson" where parsed merits judgments were stored.
   - `uv run fedcourts query --court scotus --case-name "Migliori" --limit 5`
     - Note: `--case-name` filters parsed merits judgments when paired with `--merits-judgment` (used CourtListener MCP below for the *Ritter v. Migliori* order text).

3. **Attempted attorney flag lookup (failed CLI flag):**
   - `uv run fedcourts query --court scotus --attorney "D. John Sauer" --era 2020s --limit 40`
   - Result: Failed with usage error `No such option: --attorney` (no corpus reads). Re-issued using structured `--disposition` and `--docket-number` flags below.

4. **2020s SCOTUS CVSG scan (80 denied, 80 granted, 40 GVR):**
   - `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 80`
     - Stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
     - Result: 0 CVSG cases among the 80 returned denied rows.
   - `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 80`
     - Stderr: `ranged corpus reads: 60 GET(s), 15728640 byte(s)`
     - Result: 7 recent CVSG grants (`25-944`, `24-1016`, `25-159`, `25-183`, `24-1068`, `24-889`, `24-856`), all with `distribution_count` of 3 or 4.
   - `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 40`
     - Stderr: `ranged corpus reads: 49 GET(s), 12845056 byte(s)`
     - Result: 1 recent CVSG GVR (`25-442` *Roybal*, `distribution_count: 3`).

5. **Targeted docket lookups on recent CVSG grants & companion docket `25-967`:**
   - `uv run fedcourts query --court scotus --docket-number "25-944" --include-open`
     - Stderr: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
   - `uv run fedcourts query --court scotus --docket-number "24-1068" --include-open`
     - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - `uv run fedcourts query --court scotus --docket-number "24-856" --include-open`
     - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - `uv run fedcourts query --court scotus --docket-number "25-159" --include-open`
     - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - `uv run fedcourts query --court scotus --docket-number "25-967" --include-open`
     - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Confirmed companion `25-967` (*Commonwealth of Pennsylvania v. Eakin*) remains open (`disposition: null`, `distribution_count: 3`, `distributed_for_conference: 2027-01-08`), and confirmed `24-1068` (*Monsanto*) and `25-944` (*Robinhood*) granted after a post-CVSG relist (`distribution_count: 3` with `response_requested: null`).

6. **Hydrated (`--full`) check on two post-CVSG grant priors:**
   - `uv run fedcourts query --court scotus --docket-number 24-1068 --full`
     - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)` (warm cache; floor on egress per `--full` note)
   - `uv run fedcourts query --court scotus --docket-number 25-944 --full`
     - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)` (warm cache)
   - Result: Inspected metadata confirming post-CVSG January/November grant timing (`24-1068` granted `2026-01-16`; `25-944` granted `2026-11-13`).

7. **Expanded 250-row 2020s SCOTUS CVSG sweep:**
   - `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 250`
     - Stderr: `ranged corpus reads: 30 GET(s), 7864320 byte(s)`
     - Result: Found 1 denied CVSG (`25-828` *The GEO Group, Inc. v. Ugochukwu*, `cvsg: 2026-05-18`, `denied: 2026-12-07`, `distribution_count: 4`).
   - `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 250`
     - Stderr: `ranged corpus reads: 160 GET(s), 41943040 byte(s)`
     - Result: Found 14 granted CVSGs (`25-944`, `24-1016`, `25-159`, `25-183`, `24-1068`, `24-889`, `24-856`, `24-983`, `24-699`, `24-171`, `24-345`, `23-1209`, `23-1197`, `23-217`), 11 of which had `distribution_count >= 3`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="pa", case_name="Baxter v. Philadelphia Board of Elections", fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "opinions"], num_results=10)`
   - Result (`query_id: 5e468eef`): `count: 0` (no Pennsylvania Supreme Court merits opinion in *Baxter* indexed on CourtListener).

2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Ritter v. Migliori", fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "opinions"], num_results=10)`
   - Result (`query_id: 6a71d8a5`): `count: 1` — *David Ritter v. Linda Migliori*, 143 S. Ct. 297, No. 22-30 (filed `2022-10-11`), confirming the Court's prior *Munsingwear* grant-vacate-remand order vacating the Third Circuit's earlier mail-ballot date judgment.

## 3. Web Search Lookups (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search(query='"Baxter v. Philadelphia Board of Elections" Pennsylvania Supreme Court 2026', max_results=5)`
   - Returned snippets from Petitioner Commonwealth of Pennsylvania's December 16, 2026 post-CVSG Supplemental Brief in companion No. 25-967 (`supremecourt.gov/DocketPDF/25/25-967/437768/...`) stating that *Baxter* (argued September 2025) remained pending and "likely imminent," plus Open Public Records indexing of the earlier *Baxter* stay and allocatur orders (`76 EM 2024`, `77 EM 2024`, `395 EAL 2024`).

2. `mcp_websearch_web_search(query='"25-967" "Commonwealth of Pennsylvania" "Eakin" "Supplemental" "Baxter"', max_results=5)`
   - Returned additional snippets from Pennsylvania's December 16, 2026 Supplemental Brief in No. 25-967 (urging the Court to grant certiorari or, alternatively, hold the petition pending the Pennsylvania Supreme Court's decision in *Baxter*) and from Eakin's December 15, 2026 Supplemental Brief.

3. `mcp_websearch_web_search(query='"Baxter" "Philadelphia Board of Elections" "Supreme Court of Pennsylvania" "December 2026"', max_results=5)`
   - Confirmed no merits decision in *Baxter* was issued between December 16 and December 21, 2026.

4. `mcp_websearch_web_search(query='site:pacourts.us "Baxter" "Philadelphia" 2026', max_results=5)`
   - Returned 2024 `pacourts.us` filings in *Baxter*; confirmed no December 2026 merits opinion posted on `pacourts.us`.

5. `mcp_websearch_web_search(query='"1 EAP 2025" "Baxter" Pennsylvania Supreme Court', max_results=5)`
   - Returned March 2025 merits and amicus briefs in *Baxter* (Nos. 1 EAP 2025 & 2 EAP 2025); confirmed no merits ruling posted as of December 21, 2026.
