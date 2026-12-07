# Retrieval Log

All lookups attempted beyond the provisioned case record (`data/cases/scotus/9026000141/record/`) and `metrics/statpack.md`:

## 1. Local Corpus CLI (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000141" --event "evt-order-relist-disposition" --role predictor`
   - Purpose: Resolve predictor-role file paths (no corpus read).
   - Output: Confirmed `case_id = scotus/9026000141`, `event = data/cases/scotus/9026000141/events/evt-order-relist-disposition/event.yaml`, `outcome` masked.
2. `uv run fedcourts query --help`
   - Purpose: Inspect structured CLI filter flags before querying the corpus (no corpus read).
3. `uv run fedcourts query --court scotus --docket-number 26-142`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned: 1 row (`scotus/9026000142`, *United States v. E. Jean Carroll, et al.*, `date_filed: "2026-07-30"`, `distributed_for_conference: "2026-12-11"`, `distribution_count: 2`, `disposition: null`, counsel of record Hashim M. Mooppan for petitioner United States).
4. `uv run fedcourts query --court scotus --era 2020s --limit 30`
   - Transfer: `ranged corpus reads: 16 GET(s), 4194304 byte(s)`
   - Returned: 30 recent SCOTUS cert priors in the `2020s` era (including recent December 2026 conference dispositions and distribution counts).
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 30`
   - Transfer: `ranged corpus reads: 42 GET(s), 10944512 byte(s)`
   - Returned: 30 granted SCOTUS cert petitions in the `2020s` era (e.g., *Abrams v. United States*, No. 25-1236, granted at `distribution_count: 3`).
6. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 20`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from warm local corpus service cache)
   - Returned: 20 GVR dispositions in the `2020s` era.
7. `uv run fedcourts query --court scotus --party "E. Jean Carroll" --limit 10`
   - Result: CLI usage error (exit code 2; `No such option: --party`; `0` corpus reads, `0` rows returned).

## 2. CourtListener MCP Server (`courtlistener`)

1. `courtlistener:search` — `type="o"`, `court="ca2"`, `case_name="Carroll v. Trump"`, `filed_after="2025-01-01"`, `filed_before="2026-12-07"`, `num_results=10`, `fields=["caseName", "citation", "dateFiled", "docketNumber", "cluster_id", "opinions", "judge"]`
   - Returned: 4 Second Circuit opinion clusters: `151 F.4th 50` (Sept. 8, 2025, No. 24-644, per curiam merits affirmance), `148 F.4th 110` (Aug. 8, 2025, No. 24-644, per curiam Westfall Act denial), `141 F.4th 366` (June 13, 2025, No. 23-793, companion *Carroll* appeal), and `175 F.4th 100` (Apr. 29, 2026, No. 24-644, en banc rehearing denial with concurrences/statement by Judges Merriam, Kahn, and Chin and dissent by Judge Menashi joined by Judge Park and in main part by Chief Judge Livingston).
2. `courtlistener:read_document` — `opinion_id=11812176`, `chunk_index=[0, 1, 2]`
   - Returned: `{"doc_type": "opinion", "doc_id": 11812176, "error": "No text is available for this document."}`
3. `courtlistener:read_document` — `opinion_id=11552681`, `chunk_index=[0, 1, 2, 3]`
   - Returned: `{"doc_type": "opinion", "doc_id": 11552681, "error": "No text is available for this document."}`
4. `courtlistener:search` — `type="o"`, `court="ca2"`, `citation="175 F.4th 100"`, `q=""II.E.1" OR "Westfall" OR "Helstoski""`, `fields=["caseName", "citation", "dateFiled", "opinions"]`
   - Returned: 1 matching cluster (`175 F.4th 100`) with lead snippets of Judge Menashi's dissent (joined by Judge Park, and by Chief Judge Livingston except as to Part II.E.1) and Judge Chin's statement supporting denial of rehearing en banc.
5. `courtlistener:search` — `type="o"`, `court="scotus"`, `case_name="Trump v. Carroll"`, `filed_before="2026-07-01"`, `fields=["caseName", "citation", "dateFiled", "docketNumber", "opinions"]`
   - Returned: 0 opinion-bearing results (confirming no published separate writing accompanied the earlier *Carroll* cert denial).
6. `courtlistener:search` — `type="o"`, `court="scotus"`, `citation="146 S. Ct. 458"`, `fields=["caseName", "citation", "dateFiled", "docketNumber"]`
   - Returned: 4 older unrelated opinions matching `146 L. Ed. 2d 458` / `458 U.S. 263` (again confirming no separate opinion was published at `146 S. Ct. 458` when cert was denied on Nov. 10, 2025 in the earlier *Carroll* appeal).
7. `courtlistener:search` — `type="o"`, `court="scotus"`, `filed_after="2005-01-01"`, `filed_before="2026-12-07"`, `q=""Westfall Act" OR "2679(d)""`, `num_results=20`, `fields=["caseName", "citation", "dateFiled", "docketNumber", "judge"]`
   - Returned: 11 Supreme Court decisions referencing the Westfall Act or 28 U.S.C. § 2679(d) (*Osborn v. Haley*, *Hui v. Castaneda*, *Powerex Corp. v. Reliant Energy Services*, *Simmons v. Himmelreich*, *Levin v. United States*, *Minneci v. Pollard*, *Ziglar v. Abbasi*, *Hernandez v. Mesa*, *Tanzin v. Tanvir*), confirming no recent Supreme Court decision between 2021 and December 2026 addressed § 2679(d) substitution timeliness or forfeiture.
8. `courtlistener:search` — `type="o"`, `court="scotus"`, `filed_after="2024-10-01"`, `filed_before="2026-12-07"`, `q=""denial of certiorari""`, `num_results=30`, `fields=["caseName", "citation", "dateFiled", "docketNumber", "judge"]`
   - Returned: 30 of 35 Supreme Court opinions/orders from OT2024–OT2026 mentioning `"denial of certiorari"`, used to calibrate relative authoring frequencies for `order-writers` (confirming Justice Thomas as the most frequent author of dissents and statements respecting denial, followed by Justices Alito, Gorsuch, Sotomayor, and Jackson).

## 3. Web Search

None attempted.
