# Retrieval Log — `scotus/9026000205` (`evt-order-relist-disposition`)

Mode: `forward` (`DECIDED_BEFORE` unset; `cutoff = 2026-12-08`, `snapshot_date = 2026-12-07`). No web searches (`mcp_websearch_web_search` or `google_web_search`) were performed, and no external forecasts or post-snapshot coverage of No. 26-205 were sought or consulted.

## 1. Local CLI & Corpus Queries (`uv run fedcourts ...`)

1. **Path resolution check**
   - Command: `uv run fedcourts paths --court "scotus" --docket "9026000205" --event "evt-order-relist-disposition" --role predictor`
   - Result: Confirmed `case_id = scotus/9026000205`, `corpus = corpus/corpus.db`, `event = data/cases/scotus/9026000205/events/evt-order-relist-disposition/event.yaml`, `DECIDED_BEFORE` empty.

2. **CLI flag check**
   - Command: `uv run fedcourts query --help`
   - Result: Inspected supported structured filter flags on `fedcourts query`.

3. **Citation lookup for *Utah v. Evans* (`536 U.S. 452`) + failed `--era modern` syntax attempt**
   - Command: `uv run fedcourts query --court scotus --citation "536 U.S. 452" --limit 5 && uv run fedcourts query --court scotus --disposition granted --era modern --limit 5 && uv run fedcourts query --court scotus --disposition denied --era modern --limit 5`
   - Transfer line: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: First query returned 0 rows with note that only 195 SCOTUS rows carry own parallel citations; second command exited with code 2 (`Unknown era 'modern'; an era is one decade token`) before the third ran.

4. **2020s SCOTUS priors by disposition (`granted`, `denied`, `dismissed`)**
   - Command: `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10 && echo "---DENIED---" && uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 10 && echo "---DISMISSED---" && uv run fedcourts query --court scotus --disposition dismissed --era 2020s --limit 10`
   - Transfer lines:
     - `ranged corpus reads: 41 GET(s), 10682368 byte(s)`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 10 rows each for 2020s SCOTUS `granted` (e.g., *James P. Abrams v. United States*, No. 25-1236, granted 2026-12-04 at `distribution_count = 3`), `denied`, and `dismissed` priors.

5. **Direct-appeal comparator lookup: *Castañon v. United States* (`20-1279`) and *FEC v. Ted Cruz for Senate* (`21-12`)**
   - Command: `uv run fedcourts query --court scotus --docket-number 20-1279 && uv run fedcourts query --court scotus --docket-number 21-12`
   - Transfer lines:
     - `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
     - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: Verified that *Castañon v. United States* (`scotus/72465305`, No. 20-1279, three-judge D.D.C. standing dismissal summarily affirmed on 2021-10-04 at `distribution_count = 1`) resolves to `disposition: "denied"`, and *FEC v. Ted Cruz* (`scotus/66718193`, No. 21-12, jurisdiction postponed to merits) resolves to `disposition: "granted"`.

6. **Additional three-judge direct-appeal comparator lookups (`16-865`, `22-807`, `24-109`, `21-1086`)**
   - Command: `uv run fedcourts query --court scotus --docket-number 16-865 && uv run fedcourts query --court scotus --docket-number 22-807 && uv run fedcourts query --court scotus --docket-number 24-109 && uv run fedcourts query --court scotus --docket-number 21-1086`
   - Transfer lines:
     - `ranged corpus reads: 748 GET(s), 196018176 byte(s)`
     - `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
     - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
     - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: Returned *Republican Party of Louisiana v. FEC* (`16-865`, bulk stub with `disposition: null`), *Alexander v. South Carolina State Conference of the NAACP* (`22-807`, `disposition: "granted"`), *Louisiana v. Callais* (`24-109`, `distribution_count = 3`, `disposition: "granted"`), and *Allen v. Milligan* (`21-1086`, `disposition: "granted"`).

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_search` (Opinions — lower-court opinion check by caption)**
   - Query: `type="o"`, `case_name="University of South Florida College Republicans"`, `num_results=10` (`query_id: "493d010f"`)
   - Result: 0 opinion-collection results (three-judge district court opinion indexed in RECAP rather than the opinions collection).

2. **`mcp_courtlistener_search` (RECAP Dockets — lower-court M.D. Florida docket lookup)**
   - Query: `type="d"`, `docket_number="8:25-cv-02486"`, `num_results=5` (`query_id: "81cc8b54"`)
   - Result: 2 results; located `University of South Florida College Republicans v. Lutnick`, M.D. Fla. No. `8:25-cv-02486`, `docket_id: 71353803` (filed 2025-09-15).

3. **`mcp_courtlistener_search` (SCOTUS Opinions — direct-appeal standing orders search)**
   - Query: `type="o"`, `court="scotus"`, `q=""Motion to affirm" OR "Statement as to jurisdiction" OR "probable jurisdiction" "standing""`, `num_results=10` (`query_id: "5f9cbffe"`)
   - Result: 4,636 broad hits matching `"standing"` in cert denials; too noisy, narrowed in subsequent queries.

4. **`mcp_courtlistener_search` (RECAP Documents — July 2026 orders on M.D. Fla. No. `8:25-cv-02486`)**
   - Query: `type="rd"`, `docket_number="8:25-cv-02486"`, `entry_date_filed_after="2026-07-01"`, `entry_date_filed_before="2026-07-15"`, `num_results=15` (`query_id: "79a63287"`)
   - Result: 11 filings; identified Doc. 111 (Order granting Motion to Dismiss With Prejudice, entered 2026-07-07) and Doc. 112/115/116 notices of appeal.

5. **`mcp_courtlistener_search` (SCOTUS Opinions — *Castañon v. United States*)**
   - Query: `type="o"`, `court="scotus"`, `case_name="Castanon v. United States"`, `num_results=5` (`query_id: "28ffaf72"`)
   - Result: 4 results, confirming *Castañon v. United States*, No. 20-1279, 142 S. Ct. 56 (Oct. 4, 2021) (`"The judgment is affirmed."`).

6. **`mcp_courtlistener_search` (SCOTUS Opinions — *Citizens for Constitutional Integrity*)**
   - Query: `type="o"`, `court="scotus"`, `case_name="Citizens for Constitutional Integrity"`, `num_results=5` (`query_id: "f32e03fe"`)
   - Result: 0 results.

7. **`mcp_courtlistener_search` (RECAP Documents — retrieve RECAP document ID for Doc. 111)**
   - Query: `type="rd"`, `docket_number="8:25-cv-02486"`, `document_number=111`, `num_results=5` (`query_id: "3ed3182d"`)
   - Result: 1 result — `id: 485345551`, 68 pages, `is_available: true` (`ORDER granting 96 Motion to Dismiss With Prejudice. Signed by Judge William F. Jung on 7/7/2026`).

8. **`mcp_courtlistener_read_document` (Read omitted tail of three-judge district court opinion & Judge Merryday's dissent)**
   - Call 1: `recap_document_id=485345551`, `chunk_index=[11, 12, 13, 14, 15]`, `chunk_size=8000` (`total_chars: 136793`, `total_chunks: 18`). Read majority's 28 U.S.C. § 1658(a) vs. § 2401(a) analysis and start of Judge Merryday's dissent (omitted from `petition.txt` by the 150,000-character pipeline cap).
   - Call 2: `recap_document_id=485345551`, `chunk_index=[16, 17]`, `chunk_size=8000`. Read closing pages of Judge Merryday's dissent.
   - Call 3: `recap_document_id=485345551`, `chunk_index=17`, `chunk_size=8000`. Re-read chunk 17 untruncated (confirming Judge Merryday's closing call to revisit Justice Thomas's dissent in *Utah v. Evans*, 536 U.S. at 495, 506).
   - Call 4: `recap_document_id=485345551`, `chunk_index=[14, 15]`, `chunk_size=8000`. Re-read chunks 14–15 untruncated (confirming Judge Merryday's complete standing, PES confidence-interval, redressability, and § 2401(a) analysis on pp. 57–64 of Doc. 111).

9. **`mcp_courtlistener_search` (SCOTUS Opinions — summary affirmance orders since 2017)**
   - Query: `type="o"`, `court="scotus"`, `filed_after="2017-01-01"`, `q=""The judgment is affirmed" OR "Judgment affirmed""`, `num_results=15` (`query_id: "14b747ce"`)
   - Result: 33 results, including three-judge direct-appeal summary affirmances *Republican Party of Louisiana v. FEC*, 137 S. Ct. 2178 (2017) (where Justices Thomas and Gorsuch noted they would note probable jurisdiction and set the case for oral argument), and *Independence Institute v. FEC*, 137 S. Ct. 1204 (2017).

10. **`mcp_courtlistener_search` (SCOTUS Opinions — three-judge district court direct appeals since 2020)**
    - Call 1: `type="o"`, `court="scotus"`, `filed_after="2020-01-01"`, `q=""Appeal from the United States District Court""`, `num_results=20` (`query_id: "ee7f0f2b"`) -> 9 results (truncated with opinion metadata).
    - Call 2: `type="o"`, `court="scotus"`, `filed_after="2020-01-01"`, `q=""Appeal from the United States District Court""`, compact `fields=["caseName", "dateFiled", "docketNumber", "citation"]`, `num_results=20` (`query_id: "9da1dac4"`) -> 9 results (*FEC v. Ted Cruz*, *Trump v. New York*, *Alexander v. South Carolina State Conference of the NAACP*, *Louisiana v. Callais*, *Allen v. Milligan*).

11. **`mcp_courtlistener_search` (SCOTUS Opinions — full-text check for *Citizens for Constitutional Integrity*)**
    - Query: `type="o"`, `court="scotus"`, `q=""Citizens for Constitutional Integrity""`, `num_results=5` (`query_id: "a42a8436"`)
    - Result: 0 results (confirming that census standing case arose via Tenth Circuit certiorari rather than a three-judge direct appeal opinion naming it).

## 3. Web Searches

None (`0` calls).
