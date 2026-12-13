# Retrieval Log

All lookups beyond the provisioned case inputs (`record/context.json`, `record/same-question.json`, `record/snapshots/2026-12-13.json`, `record/documents/*`, `events/evt-petition-disposition/event.yaml`, and `metrics/statpack.md`):

## 1. Corpus CLI (`fedcourts`)

1. `uv run fedcourts paths --court scotus --docket 9026000545 --event evt-petition-disposition --role predictor`
   - Confirmed `case_id` (`scotus/9026000545`), corpus path, and event path for the predictor role.
2. `uv run fedcourts query --help`
   - Checked CLI filter flags for corpus prior retrieval.
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
   - Read stats: `ranged corpus reads: 46 GET(s), 11862016 byte(s)`
   - Returned 15 recent granted SCOTUS cert dockets in OT 2026 / 2020s (through No. 26-199, granted Dec. 11, 2026); confirmed no pending granted OT 2026 case on Title VII comparator rules or ADA § 12203(a) third-party opposition.
4. `uv run fedcourts query --court scotus --docket-number 25-1406`
   - Read stats: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Returned *Emily Laughlin v. Miami-Dade County, Florida*, No. 25-1406 (`scotus/73515688`), an Eleventh Circuit Title VII / *McDonnell Douglas* cert petition (`distribution_count: 1`, `salience_score: 0.0309`), denied October 5, 2026.
5. `uv run fedcourts query --court scotus --docket-number 25-1354`
   - Read stats: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned *William J. Shelton v. Cuyahoga Metropolitan Housing Authority, et al.*, No. 25-1354 (`scotus/73500256`), a Sixth Circuit *McDonnell Douglas* cert petition (`distribution_count: 1`, `salience_score: 0.0235`), denied October 5, 2026.
6. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`
   - Read stats: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 5 recent December 2026 denied SCOTUS dockets (Nos. 26-6349, 26A815, 26A795, 26A808, 25-828) as context on recent OT 2026 order-list dispositions.

## 2. CourtListener MCP (`courtlistener`)

1. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2024-01-01", num_results=15, q='"Title VII" OR "McDonnell Douglas" OR "summary judgment" comparator', fields=["caseName", "dateFiled", "citation", "docketNumber"])`
   - Returned 237 total matches (top 15 shown), including *Ames v. Ohio Department of Youth Services*, 605 U.S. 303 / 145 S. Ct. 1540 (2025) (No. 23-1039), *Stanley v. City of Sanford*, 606 U.S. 46 (2025) (No. 23-997), and *Muldrow v. City of St. Louis*, 601 U.S. 346 (2024) (No. 22-193).
2. `mcp_courtlistener_search(type="o", court="ca11", filed_after="2025-01-01", num_results=10, q='"Ismael v. Roundtree" OR ("Lewis v. City of Union City" AND "Ames")', fields=["caseName", "dateFiled", "citation", "cluster_id"])`
   - Failed with HTTP 429 rate-limit error (`Rate limit exceeded: 25/min. Expected available in 24 seconds.`).
3. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2025-01-01", num_results=10, q='"Ames v. Ohio" OR "similarly situated in all material respects" OR "12203(a)"', fields=["caseName", "dateFiled", "citation", "cluster_id"])`
   - Failed with HTTP 429 rate-limit error (`Rate limit exceeded: 25/min. Expected available in 24 seconds.`).
4. `mcp_courtlistener_search(type="o", court="ca11", filed_after="2025-01-01", num_results=5, q='"Ismael v. Roundtree"', fields=["caseName", "dateFiled", "citation", "cluster_id"])`
   - Succeeded after the rate-limit window; returned 3 Eleventh Circuit decisions from 2026 citing *Ismael v. Roundtree*, 161 F.4th 752 (11th Cir. 2025) (*Harrius Johnson v. Miami-Dade County*, 169 F.4th 1301 (11th Cir. Mar. 19, 2026); *Jeremy Ellis v. Sheriff, Hillsborough County Florida* (Aug. 25, 2026); *Dr. Lesley Williams v. Board of Regents of the University System of Georgia* (Sept. 4, 2026)).

## 3. Web Search MCP (`websearch`)

1. `mcp_websearch_web_search(query='"26-545" "Lugo" "Birmingham" supremecourt.gov', max_results=5)`
   - Confirmed on `supremecourt.gov` that No. 26-545 remains pending following its December 9, 2026 distribution for the January 8, 2027 Conference, with no subsequent docket entries or respondent filings; also surfaced descriptive docket-tracker summaries (no forecast or odds).
2. `mcp_websearch_web_search(query='"Supreme Court" granted certiorari 2026 "Title VII" OR "McDonnell Douglas" OR "12203(a)" OR "comparator"', max_results=5)`
   - Returned October 2026 employment-law analyses reporting that on October 5, 2026 the Supreme Court denied certiorari in *Shelton v. Cuyahoga Metropolitan Housing Authority* (No. 25-1354) and *Laughlin v. Miami-Dade County* (No. 25-1406), again declining to revisit *McDonnell Douglas* (following earlier denials in *Hittle v. City of Stockton* and *Licinio v. State of New York*), with no granted OT 2026 cases on Title VII comparators or ADA § 12203(a).
3. `mcp_websearch_web_search(query='"Holloway v. Procter & Gamble" OR "Laughlin v. Miami-Dade" "Supreme Court" certiorari 2026', max_results=5)`
   - Returned case summaries and commentary on *Holloway v. Procter & Gamble Manufacturing Co.* (5th Cir. Aug. 3, 2026) and the October 5, 2026 cert denials in *Laughlin v. Miami-Dade County* (No. 25-1406) and *Shelton* (No. 25-1354).
