# Retrieval Log

## Corpus CLI Lookups (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000765" --event "evt-petition-arrival-disposition" --role predictor`
   - Transfer line: *(none — path helper only)*
   - Result: Confirmed `case_id` (`scotus/9026000765`), `corpus` (`corpus/corpus.db`), and `event` path (`data/cases/scotus/9026000765/events/evt-petition-arrival-disposition/event.yaml`).

2. `uv run fedcourts query --help`
   - Transfer line: *(none — CLI usage check)*
   - Result: Inspected structured filter flags prior to querying corpus priors.

3. `uv run fedcourts query --court scotus --era 2020s --limit 10`
   - Transfer line: `ranged corpus reads: 8 GET(s), 2097152 byte(s)`
   - Result: Returned 10 recent 2020s resolved SCOTUS records (including OT2026 granted dockets such as `26-96`, *Department of the Interior v. Shoshone-Bannock Tribes*) to inspect recent Term priors and stored `distribution_count` / disposition fields.

4. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer line: `ranged corpus reads: 31 GET(s), 8126464 byte(s)`
   - Result: Returned 10 recently granted 2020s SCOTUS dockets.

5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 30`
   - Transfer line: `ranged corpus reads: 9 GET(s), 2359296 byte(s)`
   - Result: Returned 30 recently granted 2020s SCOTUS dockets; verified that no recently granted OT2026 merits docket involves Federal Rule of Bankruptcy Procedure 9019(a) settlement approval or 11 U.S.C. §§ 349(b)(3) / 541(a)(5)(A) / 1306(a)(1) post-dismissal revesting that could trigger a hold or GVR.

6. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from warm cache)
   - Result: Returned 10 recent 2020s denied SCOTUS applications and cert petitions (including once-distributed cert denial `26-163`, *Almonor v. United States*, `distribution_count: 1`), confirming stored `distribution_count` behavior at resolution.

## CourtListener MCP Lookups (`courtlistener`)

1. `mcp_courtlistener_search(type="o", court="scotus", q=""Rule 9019" OR ("349(b)(3)" AND "1306")", num_results=10, fields=["caseName", "dateFiled", "citation", "docketNumber"])`
   - `query_id`: `92a7ac43`
   - Result: `count: 0` (no Supreme Court opinions addressing Rule 9019 or the §§ 349(b)(3)/1306 intersection).

2. `mcp_courtlistener_search(type="o", court=["ca1", "ca2", "ca3", "ca4", "ca5", "ca6", "ca7", "ca8", "ca9", "ca10", "ca11", "cadc"], filed_after="2015-01-01", q=""Rule 9019" "fair and equitable" debtor objection surplus", num_results=10, fields=["caseName", "court_id", "dateFiled", "citation", "docketNumber"])`
   - `query_id`: `c38d345e`
   - Result: `count: 0` (no post-2015 circuit decisions matching a split on surplus-estate debtor objections under Rule 9019's "fair and equitable" standard).

3. `mcp_courtlistener_search(type="o", court="scotus", q=""390 U.S. 414" OR "Rule 9019(a)"", num_results=10, fields=["caseName", "dateFiled", "citation", "docketNumber"])`
   - `query_id`: `65cea912`
   - Result: `count: 7` (returned *Protective Committee for Independent Stockholders of TMT Trailer Ferry, Inc. v. Anderson*, 390 U.S. 414 (1968), and six older Supreme Court opinions citing 390 U.S. 414; confirmed no modern Supreme Court review or conflict concerning Rule 9019(a) settlement approvals).

## Web Searches

- None attempted.
