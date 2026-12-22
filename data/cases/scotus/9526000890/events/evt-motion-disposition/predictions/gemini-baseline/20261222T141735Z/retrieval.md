# Retrieval Log — `scotus/9526000890` (`evt-motion-disposition`, `20261222T141735Z`)

All external lookups were bounded strictly to historical priors decided prior to the event's arrival date (`2026-11-23`) and general Supreme Court precedent on stay standards and state-judgment finality. No queries were run for docket `26A890`, its subsequent history, or any forecast of this case, and no web searches were attempted.

## Corpus Queries (`fedcourts query`)

1. **Recent 2020s resolved SCOTUS priors (bounded before `2026-11-23`):**
   - Command: `uv run fedcourts query --court scotus --era 2020s --decided-before 2026-11-23 --limit 10`
   - Transfer stderr: `ranged corpus reads: 37 GET(s), 9699328 byte(s)`
   - Result: Returned 10 resolved SCOTUS dockets decided on or before `2026-11-19` (predominantly cert denials and capital petitions resolved just prior to `2026-11-23`).

2. **Reporter-citation lookup check (`558 U.S. 183`, `529 U.S. 460`):**
   - Command: `uv run fedcourts query --court scotus --citation "558 U.S. 183" --citation "529 U.S. 460" --decided-before 2026-11-23 --limit 5`
   - Transfer stderr: `ranged corpus reads: 8 GET(s), 2097152 byte(s)`
   - Result: 0 rows returned (CLI noted that `--citation` matches only the 195 SCOTUS rows carrying populated parallel reporter citations and recommended CourtListener MCP for known-citation lookups).

3. **Prefix probe on `--docket-number` (`25A`):**
   - Command: `uv run fedcourts query --court scotus --docket-number "25A" --decided-before 2026-11-23 --limit 15`
   - Transfer stderr: `ranged corpus reads: 765 GET(s), 200409088 byte(s)`
   - Result: 0 rows returned (`--docket-number` matches exact docket numbers rather than prefixes).

4. **Recent 2020s granted SCOTUS cases and substantive applications (bounded before `2026-11-23`):**
   - Command: `uv run fedcourts query --court scotus --disposition granted --era 2020s --decided-before 2026-11-23 --limit 10`
   - Transfer stderr: `ranged corpus reads: 3 GET(s), 786432 byte(s)`
   - Result: Returned 10 granted SCOTUS rows resolved before `2026-11-23`, including three granted OT2026 substantive interim applications (`26A560`, *Mullin v. Friends of the Ruidosa Church*; `26A512`, *Scanlan v. Coalition for Open Democracy*; and `26A476`, *FCC v. Brown*), all of which featured federal or state official applicants, full-Court referrals, responses, and amicus support.

## CourtListener MCP Lookups

1. **`mcp_courtlistener_search` — Stay pending certiorari standard (*Hollingsworth v. Perry*):**
   - Parameters: `{"type": "o", "court": "scotus", "citation": "558 U.S. 183", "num_results": 3, "fields": ["caseName", "citation", "dateFiled", "cluster_id", "opinions"]}`
   - Result: Verified *Hollingsworth v. Perry*, 558 U.S. 183 (decided `2010-01-13`, `cluster_id: 1747`), setting forth the three-part standard for a stay pending certiorari.

2. **`mcp_courtlistener_search` — Citation query (`420 U.S. 469`):**
   - Parameters: `{"type": "o", "court": "scotus", "citation": "420 U.S. 469", "num_results": 3, "fields": ["caseName", "citation", "dateFiled", "cluster_id", "opinions"]}`
   - Result: Returned 3 top matches whose parallel citation strings partially matched `420` / `469` (*Hydro Aluminium*, *Silverstein*, *Burns v. Alcala*); refined via `case_name` below.

3. **`mcp_courtlistener_search` — State-court finality under 28 U.S.C. § 1257 (*Cox Broadcasting Corp. v. Cohn*):**
   - Parameters: `{"type": "o", "court": "scotus", "case_name": "Cox Broadcasting Corp. v. Cohn", "num_results": 3, "fields": ["caseName", "citation", "dateFiled", "cluster_id"]}`
   - Result: Verified *Cox Broadcasting Corp. v. Cohn*, 420 U.S. 469 (decided `1975-03-03`, `cluster_id: 109207`), governing finality of state-court judgments under 28 U.S.C. § 1257.

## Web Searches

- None attempted.
