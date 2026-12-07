# Retrieval Log

All external lookups beyond the provisioned case inputs (`data/cases/scotus/9026000449/record/`, `event.yaml`, and `metrics/statpack.md`) are listed below. In accordance with the prediction rules, no query sought this case's (`26-449` / `JenKings v. White-Jenkins`) own disposition, post-cutoff docket state, or any external forecast.

## 1. Corpus Queries (`fedcourts query`)

1. **Command:**
   `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 10` (executed in one compound shell command alongside `--disposition denied --limit 10` and `--citation "581 U.S. 214" --limit 5`)
   - **Stderr read stats:** `ranged corpus reads: 44 GET(s), 11468800 byte(s)` (printed on the initial cold read; trailing stderr lines from the two chained sub-queries in the same shell invocation were truncated by the CLI output cap, and the citation query was re-run standalone below).
   - **Result:** Returned recent 2020s SCOTUS GVR priors (e.g., `scotus/9026005378`, `scotus/9026005401`) illustrating post-merits holdover GVR cleanup patterns.

2. **Command:**
   `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
   - **Stderr read stats:** `ranged corpus reads: 2 GET(s), 524288 byte(s)`
   - **Result:** Returned 15 recent OT2026 granted dockets, including the lead pending case cited in petitioner's supplemental brief: `scotus/73500251` (*Roxane M. Marschner v. Richard A. Marschner*, No. `25-1349`, filed `2026-06-03`, distributed `2026-09-28` with `distribution_count: 1`, `cvsg_date: null`, granted `2026-10-01`, `last_live_polled: 2026-12-05`, showing counsel Adam G. Unikowsky for petitioner, Johanna Petronella Clyborne for respondent, and amici Military Spouse JD Network and American Academy of Matrimonial Lawyers, with no Solicitor General filing recorded).

3. **Command:**
   `uv run fedcourts query --court scotus --citation "581 U.S. 214" --citation "490 U.S. 581" --limit 5`
   - **Stderr read stats:** `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - **Result:** Empty result with CLI note explaining that `--citation` matches only a row's own stored reporter citations (populated on 195 SCOTUS rows) rather than a citing-cases graph.

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_search`** (`type="o"`, `case_name="Marschner v. Marschner"`, `num_results=5`, `fields=["caseName","court","dateFiled","citation","cluster_id","opinions","snippet"]`)
   - **Result:** Failed with `HTTP 429: {'detail': 'Request was throttled. Rate limit exceeded: 1400/day. Expected available in 5542 seconds.'}`.

2. **`mcp_courtlistener_search`** (`type="o"`, `citation="344 So. 3d 621"`, `num_results=5`, `fields=["caseName","court","dateFiled","citation","cluster_id","opinions","snippet"]`)
   - **Result:** Failed with `HTTP 429: {'detail': 'Request was throttled. Rate limit exceeded: 1400/day. Expected available in 5542 seconds.'}`.

## 3. Web Searches (`mcp_websearch_web_search`)

1. **Query:** `"Marschner v. Marschner" "25-1349"` (`max_results=5`)
   - **Result:** Confirmed Supreme Court docket metadata and question presented for *Roxane M. Marschner v. Richard A. Marschner*, No. 25-1349 (lower court: Supreme Court of North Dakota, No. 20250066, decided March 4, 2026; docketed June 3, 2026; cert granted October 1, 2026 on whether the USFSPA requires state courts to refuse enforcement of indemnification provisions in divorce settlement agreements).

2. **Query:** `"25-1349" "Marschner" "indemnification" "Howell" "Mansell"` (`max_results=5`)
   - **Result:** Returned snippets from the November 20, 2026 top-side merits amicus brief of Military Spouse JD Network in No. 25-1349 and SCOTUSblog's case page summarizing the contract-law (*American Airlines v. Wolens*) vs. USFSPA/*Howell* preemption arguments.

3. **Query:** `"25-1349" "Marschner" "Solicitor General" OR "Brief for the United States"` (`max_results=5`)
   - **Result:** Returned snippets from petitioner Roxane Marschner's September 8, 2026 cert-stage reply brief in No. 25-1349 (addressing whether the indemnification term was agreed vs. court-imposed) and confirmed no top-side merits amicus brief by the Solicitor General appeared in search results.
