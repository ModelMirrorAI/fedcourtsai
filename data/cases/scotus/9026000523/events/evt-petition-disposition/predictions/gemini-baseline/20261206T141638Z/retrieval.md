# Retrieval Log

## `fedcourts` CLI Calls
1. `uv run fedcourts paths --court "scotus" --docket "9026000523" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Resolved case/corpus/event paths and CLI filter flags; no ranged corpus reads.
2. `uv run fedcourts query --court scotus --era 2020s --limit 10`
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 10 recent 2020s SCOTUS resolved rows (cert denials and interim substantive applications) to verify schema and live-channel field population.
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - `ranged corpus reads: 41 GET(s), 10682368 byte(s)`
   - Returned 10 recent 2020s granted SCOTUS cert rows (e.g., *Abrams v. United States*, No. 25-1236, granted after 3 distributions with multiple amici) for comparison against a single-distribution zero-amicus waived petition.
4. `uv run fedcourts validate --help` (and subsequent `uv run fedcourts validate data --cell ...` validation run)
   - Checked CLI validation syntax and validated cell artifacts offline; no ranged corpus reads.

## LocalCommitted Statpack / Reference Reads (beyond provisioned `record/`)
- Read `metrics/statpack.md`, `metrics/statpack.json`, and `metrics/amicus-line.json` (plus inline Python arithmetic checks over `metrics/statpack.json`) to verify pooled OT2017–OT2025 base rates for `sal-v10` and `sal-v9` `baseline` reached/terminal arms, paid vs. IFP fee classes, and GVR shares of cert grants.

## CourtListener MCP Lookups
1. `mcp_courtlistener_search(type="o", court="scotus", q='"cumulative error" "civil"', fields=["caseName", "citation", "dateFiled", "docketNumber", "status"], num_results=10)`
   - Returned 3 opinion-cluster entries for *Glossip v. Oklahoma*, 604 U.S. 226 (2025) (No. 22-7466).
2. `mcp_courtlistener_search(type="o", court="scotus", q='"AutoZoners" OR ("cumulative error" AND "civil trial") OR ("Zimmerman Brush" AND "jury instruction")', fields=["caseName", "citation", "dateFiled", "docketNumber", "status"], num_results=10)`
   - Returned 2 entries: *Nayonn Gray v. Autozoners, LLC*, 143 S. Ct. 2496 (May 22, 2023) (No. 22-917, cert. denied on Fourth Circuit civil cumulative-error comparator cited in the petition), and *Thomas v. Arn*, 474 U.S. 140 (1985) (No. 84-5630).

## Web Searches
- None (`google_web_search` and `web_fetch` were not called). No lookup of this case's own post-snapshot docket, disposition, or external forecasts was attempted.
