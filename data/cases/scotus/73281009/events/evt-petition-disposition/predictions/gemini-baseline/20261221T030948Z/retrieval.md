# Retrieval Log

Mode: `forward` (`DECIDED_BEFORE` unset). No queries were run for the outcome of `25-967` or `25-962`; external checks were limited to corpus priors, cited Supreme Court / state-court precedent, and checking whether the parallel Pennsylvania Supreme Court appeal in *Baxter v. Philadelphia Board of Elections* (Nos. 1 & 2 EAP 2025) had been decided between December 16 and December 21, 2026.

## Local CLI & Corpus Queries

1. `uv run fedcourts paths --court "scotus" --docket "73281009" --event "evt-petition-disposition" --role predictor`
   - Resolved `case_id: scotus/73281009`, `corpus: corpus/corpus.db`, and `event: data/cases/scotus/73281009/events/evt-petition-disposition/event.yaml`.
2. `uv run fedcourts query --help`
   - Checked structured filter flags before querying the corpus.
3. `uv run fedcourts query --court scotus --docket-number 25-962` (chained in shell with `uv run fedcourts query --court scotus --docket-number 24-363` and `uv run fedcourts query --court scotus --merits-judgment vacated --case-name Migliori`)
   - Transfer line reported on first query: `ranged corpus reads: 17 GET(s), 4456448 byte(s)` (trailing stdout/stderr of the chained `24-363` and `--case-name Migliori` lookups was truncated in terminal display).
   - Returned companion docket `scotus/73281002` (*Republican National Committee, et al. v. Bette Eakin, et al.*).
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`
   - Transfer line: `ranged corpus reads: 39 GET(s), 10223616 byte(s)`
   - Returned 10 recent 2020s granted SCOTUS petitions (including post-CVSG grant `25-944`, *Robinhood Markets v. Sodha*, with `cvsg_date: 2026-06-01` and `distribution_count: 3`).
5. `uv run fedcourts query --court scotus --docket-number 22-30` (chained in shell with `uv run fedcourts query --court scotus --disposition other --era 2020s --limit 5`)
   - Transfer line reported on first query: `ranged corpus reads: 22 GET(s), 5767168 byte(s)` (trailing output of `--disposition other` truncated in terminal display).
   - Returned `scotus/72475626` (*David Ritter v. Linda Migliori, et al.*, No. 22-30, `disposition: "gvr"`).
6. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 8` (chained in shell with `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 8`)
   - Transfer line reported on first query: `ranged corpus reads: 7 GET(s), 1835008 byte(s)` (trailing output of `--disposition denied` truncated in terminal display).
   - Returned recent 2020s GVR dispositions (including post-CVSG GVR `25-442`, *Roybal v. Griffith*, `cvsg_date: 2026-06-30`, `distribution_count: 3`).
7. `uv run fedcourts query --court scotus --docket-number 25A691`
   - Transfer line: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
   - Confirmed `25A691` (linked on companion `25-962`) was a routine time-extension application (`application_kind: "extension"`, granted Dec. 12, 2025).

## CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `court="pa"`, `case_name="Baxter v. Philadelphia"`, `filed_after="2025-01-01"`, `fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id"]`)
   - Returned `count: 0` (`query_id: 792c3470`); confirmed no 2025–2026 Pennsylvania Supreme Court merits opinion indexed under that caption on CourtListener.
2. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Watson v. Republican National Committee"`, `fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id"]`)
   - Returned `count: 3` (`query_id: a6d5bd7a`), locating the merits decision at `146 S. Ct. 2165` (`cluster_id: 10881680`, decided `2026-06-29`, No. 24-1260).
3. `mcp_courtlistener_search` (`type="o"`, `court="pa"`, `case_name="Center for Coalfield Justice v. Washington County Board of Elections"`, `fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id"]`)
   - Returned `count: 1` (`query_id: bc267bff`), `327 A.3d 184` (`cluster_id: 11126095`, filed `2024-10-05`, No. 259 WAL 2024).
4. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10881680`, `fields=["id", "case_name", "date_filed", "judges", "syllabus", "sub_opinions"]`)
   - Retrieved syllabus and authorship (`Amy Coney Barrett`) for *Watson v. Republican National Committee*, `146 S. Ct. 2165` (decided June 29, 2026 — the same day as the CVSG order in Nos. 25-962 and 25-967).

## Web Searches (`websearch` MCP Server)

1. `mcp_websearch_web_search` (`query=""Baxter v. Philadelphia Board of Elections" Pennsylvania Supreme Court 2026"`, `max_results=5`)
   - Returned Pennsylvania's December 16, 2026 post-CVSG supplemental brief PDF confirming *Baxter* was argued in September 2025 and remained pending as of December 16, 2026; no post-December-16 ruling surfaced.
2. `mcp_websearch_web_search` (`query=""5 EAP 2025" OR "6 EAP 2025" "Baxter" Pennsylvania Supreme Court"`, `max_results=5`)
   - Returned Pennsylvania Supreme Court merits/amicus brief PDFs identifying the *Baxter* appeal docket numbers as `1 EAP 2025` and `2 EAP 2025`.
3. `mcp_websearch_web_search` (`query=""1 EAP 2025" "Baxter" Pennsylvania Supreme Court"`, `max_results=5`)
   - Returned briefing PDFs in `1 EAP 2025` and `2 EAP 2025`; confirmed no Pennsylvania Supreme Court decision had been published through December 21, 2026.
