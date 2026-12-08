# Retrieval Log

Mode: `forward` (`snapshot_date: 2026-12-08`). No query sought this case's own disposition or any external forecast of this case. All calls attempted beyond the provisioned inputs and committed `metrics/` artifacts are listed below, including rate-limited and CLI usage-error calls:

## 1. Corpus CLI (`uv run fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 24-1027`
   - Transfer line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: 1 row — `scotus/72483499`, *Invenergy Thermal LLC, et al. v. Casey Sixkiller, Director, Washington State Department of Ecology*, No. 24-1027 (`originating_court: "ca9"`, `originating_docket_number: "23-3857"`, `date_filed: "2025-03-26"`, `date_decided: "2025-10-06"`, `disposition: "denied"`, `distribution_count: 2`, `cvsg_date: null`, `response_requested: null`).
2. `uv run fedcourts query --court scotus --docket-number 22-601` (executed once chained with `24-1027` above and re-issued once standalone to inspect the untruncated JSON output)
   - Transfer lines: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (initial call); `ranged corpus reads: 0 GET(s), 0 byte(s)` (warm-cache re-read).
   - Result: 1 row — `scotus/72476963`, *Peter Lake, Chairman, Public Utility Commission of Texas, et al. v. NextEra Energy Capital Holdings, Incorporated, et al.*, No. 22-601 (`originating_court: "ca5"`, `date_filed: "2022-12-30"`, `cvsg_date: "2023-03-06"`, `date_decided: "2023-12-11"`, `disposition: "denied"`, `distribution_count: 3`).
3. `uv run fedcourts query --court scotus --party "Energy Michigan" --limit 5` (chained with `--party` lookups for `Michigan Public Service`, `LSP Transmission`, and `Rhode Island Turnpike`)
   - Result: CLI usage error (`No such option: --party`); stopped immediately upon seeing `fedcourts query` has no `--party` filter.
4. `uv run fedcourts query --court scotus --attorney "Theodore J. Boutrous Jr." --limit 25`
   - Result: CLI usage error (`No such option: --attorney`).
5. `uv run fedcourts query --court scotus --citation "519 U.S. 278"` (*General Motors Corp. v. Tracy*)
   - Transfer line: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned, with coverage note (`only 195 row(s) in scope (scotus) carry any reporter citation at all`).
6. `uv run fedcourts query --court scotus --citation "598 U.S. 356"` (*National Pork Producers Council v. Ross*)
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 0 rows returned, with the same `citations` column coverage note.

## 2. CourtListener MCP (`mcp_courtlistener_search`)

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="Michigan Public Service", num_results=10, fields=["caseName", "docketNumber", "dateFiled", "cluster_id", "snippet"])`
   - Result: Error — `HTTP 429: Rate limit exceeded: 1400/day`. Degraded gracefully without retrying CourtListener MCP.
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="LSP Transmission", num_results=10, fields=["caseName", "docketNumber", "dateFiled", "cluster_id", "snippet"])`
   - Result: Error — `HTTP 429: Rate limit exceeded: 1400/day` (parallel call in the same turn).

## 3. Web Search MCP (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search(query=""Michigan Public Service" "Energy Michigan" "126 F.4th 476" certiorari", max_results=5)`
   - Result: 5 results covering *Energy Michigan, Inc. v. Michigan Public Service Commission*, 126 F.4th 476 (6th Cir. Jan. 16, 2025) (oral argument and Sixth Circuit opinion remanding for strict-scrutiny evaluation; no Supreme Court certiorari grant or pending petition surfaced).
2. `mcp_websearch_web_search(query=""Invenergy Thermal" "23-3857" -PacifiCorp", max_results=5)`
   - Result: 5 results confirming *Invenergy Thermal LLC v. Watson*, No. 23-3857, 2024 WL 5205745 (9th Cir. Dec. 24, 2024), was an unpublished Ninth Circuit decision involving an independent wholesale power generator (Grays Harbor Energy), with certiorari denied October 6, 2025 (*Invenergy Thermal LLC v. Sixkiller*, No. 24-1027).
3. `mcp_websearch_web_search(query=""LSP Transmission Holdings II" "Huston" certiorari OR "Rhode Island Turnpike" "123 F.4th 27" certiorari -PacifiCorp", max_results=5)`
   - Result: 5 results showing *LSP Transmission Holdings II, LLC v. Huston*, 131 F.4th 566 (7th Cir. Mar. 13, 2025), vacated a preliminary injunction for lack of Article III standing/redressability.
4. `mcp_websearch_web_search(query=""Day v. Henry" "129 F.4th" certiorari -PacifiCorp", max_results=5)`
   - Result: 5 results showing *Day v. Henry*, 129 F.4th 1197 (9th Cir. 2025), was withdrawn and replaced by an amended opinion on September 5, 2025 and turned on Twenty-first Amendment / *Granholm* / *Tennessee Wine* three-tier alcohol regulation (one snippet also indexed a June 2025 Ninth Circuit opening-brief table of authorities citing the district court ruling in *Day v. Henry*; no Supreme Court cert disposition or forecast).
5. `mcp_websearch_web_search(query=""22-601" "NextEra" "Solicitor General" "Tracy" -PacifiCorp", max_results=5)`
   - Result: 5 results surfacing snippets from the Solicitor General's October 2023 CVSG brief in *Lake v. NextEra Energy Capital Holdings, Inc.*, No. 22-601 (2023 WL 7002451), and the Sixth Circuit's opinion in *Energy Michigan*, confirming the United States argued *Tracy* is confined to its retail natural-gas monopoly setting while recommending cert denial in *NextEra* for lack of a circuit split.
