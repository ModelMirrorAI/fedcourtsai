# Retrieval Log

All external lookups beyond the provisioned files in `data/cases/scotus/9026000318/record/` were strictly limited to prior resolved comparator petitions and cited circuit-split precedents (never querying docket `26-318` / `PacifiCorp v. Sixkiller` or any post-event activity).

## 1. Corpus Lookups (`fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 24-1027 --decided-before 2026-10-28`
   - Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned: 1 row — `scotus/72483499`, *Invenergy Thermal LLC, et al. v. Casey Sixkiller, Director, Washington State Department of Ecology*, docket `24-1027`, filed `2025-03-26`, distributed `2025-09-29` (`distribution_count: 2`), `disposition: "denied"` on `2025-10-06`, `cvsg_date: null`, `salience_score: 0.0248`.
2. `uv run fedcourts query --court scotus --docket-number 22-601 --decided-before 2026-10-28` (run twice: once paired with `24-1027` where output tail was truncated in display, and once standalone to read all fields)
   - Stderr (first call): `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Stderr (second standalone read): `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Returned: 1 row — `scotus/72476963`, *Peter Lake, Chairman, Public Utility Commission of Texas, et al. v. NextEra Energy Capital Holdings, Incorporated, et al.*, docket `22-601`, filed `2022-12-30`, `cvsg_date: "2023-03-06"`, `distribution_count: 3`, `disposition: "denied"` on `2023-12-11`, `salience_score: 0.4197`.
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2026-10-28 --limit 10`
   - Stderr: `ranged corpus reads: 42 GET(s), 10944512 byte(s)`
   - Returned: 10 recent OT2025/OT2026 granted SCOTUS priors (`26A512`, `26-12`, `26-204`, `26A476`, `25-1103`, `25-7026`, `25-1343`, `25-1131`, `25-1349`, `26-104`), used to inspect corpus `distribution_count`, `response_requested`, and `salience_score` distributions on recent grants.
4. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026-10-28 --limit 10`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from cached range blocks)
   - Returned: 10 recent OT2026 denied SCOTUS priors (`26A500`, `26A499`, `26A535`, `26A532`, `26A555`, `26A556`, `26A416`, `26A545`, `26-5865`, `26A524`).

## 2. CourtListener MCP Lookups (`mcp_courtlistener_search`)

All four CourtListener MCP calls failed due to upstream API rate limiting / gateway timeouts:

1. `mcp_courtlistener_search(type="o", case_name="Invenergy Thermal", filed_before="2026-10-28", fields=["caseName","court_id","dateFiled","docketNumber","citation","cluster_id","opinions"], num_results=10)`
   - Result: Error `HTTP 429: Request was throttled. Rate limit exceeded: 1400/day. Expected available in 125 seconds.`
2. `mcp_courtlistener_search(type="o", case_name="Energy Michigan", filed_before="2026-10-28", fields=["caseName","court_id","dateFiled","docketNumber","citation","cluster_id","opinions"], num_results=10)`
   - Result: Error `HTTP 429: Request was throttled. Rate limit exceeded: 1400/day. Expected available in 36 seconds.`
3. `mcp_courtlistener_search(type="d", court="scotus", case_name="Energy Michigan", filed_before="2026-10-28", fields=["caseName","court_id","dateFiled","docketNumber","docket_id"], num_results=10)`
   - Result: Error `HTTP 429: Request was throttled. Rate limit exceeded: 1400/day. Expected available in 11 seconds.`
4. `mcp_courtlistener_search(type="o", citation="126 F.4th 476", fields=["caseName","court_id","dateFiled","docketNumber","citation","cluster_id","opinions"], num_results=5)`
   - Result: Error `HTTP 504` (CourtListener upstream gateway timeout / overload HTML error page).

## 3. Web Search (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search(query=""Energy Michigan" "126 F.4th 476" OR "LSP Transmission" "131 F.4th 566" certiorari", max_results=5)`
   - Returned 5 results:
     - Supreme Court reply brief PDF in *Invenergy Thermal LLC v. Sixkiller*, No. 24-1027 (filed July 16, 2025), confirming that *Invenergy Thermal* explicitly briefed *Energy Michigan, Inc. v. Michigan Public Service Comm'n*, 126 F.4th 476 (6th Cir. 2025), and *NextEra Energy Capital Holdings, Inc. v. Lake*, 48 F.4th 306 (5th Cir. 2022), before the Court denied certiorari on October 6, 2025 (`146 S. Ct. 94`);
     - Opinion summaries of *LSP Transmission Holdings II, LLC v. Huston*, 131 F.4th 566 (7th Cir. Mar. 13, 2025), confirming the Seventh Circuit majority reversed the preliminary injunction for lack of Article III standing;
     - SCOTUSblog and BIO entries for *LSP Transmission Holdings, LLC v. Sieben*, No. 20-641 (cert. denied Mar. 1, 2021), and no record of any cert petition from *Energy Michigan* (126 F.4th 476) or *LSP Transmission II* (131 F.4th 566).
