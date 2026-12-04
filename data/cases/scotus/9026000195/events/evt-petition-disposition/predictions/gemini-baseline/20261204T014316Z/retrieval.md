# Retrieval Log — `scotus/9026000195` (`evt-petition-disposition`)

All lookups beyond the provisioned case inputs (`record/`, `event.yaml`, `schemas/`, and `metrics/statpack.md` / `metrics/statpack.json`) are logged below, including CLI help/path calls, failed flag invocations, and zero-hit lookups. No lookup targeted the disposition or post-snapshot state of *Jimenez v. Ansari* (No. 26-195), and zero web searches were performed.

## 1. `fedcourts` CLI Invocations

1. **Path resolution and CLI flag inspection (no corpus transfer):**
   - `uv run fedcourts paths --court "scotus" --docket "9026000195" --event "evt-petition-disposition" --role predictor`
     - Returned resolved paths (`case_id: scotus/9026000195`, `corpus: corpus/corpus.db`, `event: .../event.yaml`). No transfer line.
   - `uv run fedcourts query --help`
     - Returned structured-filter flag documentation. No transfer line.
   - `uv run fedcourts open-events --help`
     - Returned flag documentation confirming `open-events` requires `--docket` or `--docket-number`. No transfer line.

2. **Corpus prior queries (`fedcourts query`) and `open-events` attempts:**
   - `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`
     - stderr: `ranged corpus reads: 4 GET(s), 1048576 byte(s)`
     - Returned 5 resolved denied SCOTUS rows from the 2020s (inspecting live-slice row schema and signal population).
   - `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5` (chained after the command above)
     - Executed against the warm corpus cache; returned 5 resolved granted SCOTUS rows from the 2020s.
   - `uv run fedcourts open-events --court scotus --stage cert` (chained at the end of the same shell command)
     - Failed with Click usage error: `No such option: --stage` (exit code 2; no corpus transfer).
   - `uv run fedcourts query --court scotus --text "Olsen" --limit 10`
     - Failed with Click usage error: `No such option: --text` (confirming `query` takes structured flags rather than free-text search; chained commands in the same line did not run; no corpus transfer).
   - `uv run fedcourts query --court scotus --docket-number 25-378`
     - stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
     - Returned `scotus/73277507` (*Donald Olsen v. Aaron Salter*, Docket No. `25-378`, originating court `ca6` No. `22-1656`, counsel Mary Massaron / Mark Granzotto / International Municipal Lawyers Association, `cvsg_date: null`, `distribution_count: 1`, `distributed_for_conference: "2026-02-20"`, `date_cert_denied: "2026-02-23"`, `disposition: "denied"`, `has_opinion: false`, `salience_version: "sal-v10"`, `salience_score: 0.0235`).
   - `uv run fedcourts open-events --court scotus --limit 25` (chained after the `25-378` query above)
     - Failed with Click usage error: `No such option: --limit` (no transfer line).

## 2. CourtListener MCP Invocations

1. `mcp_courtlistener_search(type="o", court="ca6", case_name="Ansari v. Jimenez", fields=["caseName", "docketNumber", "dateFiled", "citation", "judge", "cluster_id", "docket_id"])`
   - Returned 1 result: *Alexandre Ansari v. Moises Jimenez*, 176 F.4th 494, No. 24-1743 (6th Cir. May 14, 2026), `cluster_id=10859045`, `docket_id=69438853`, panel Judges Batchelder, Gilman, and Larsen.
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Olsen v. Salter", fields=["caseName", "docketNumber", "dateFiled", "citation", "judge", "cluster_id", "docket_id", "snippet"])`
   - Returned 1 result: *Donald Olsen v. Aaron Salter.*, 146 S. Ct. 1609, No. 25-378 (U.S. Feb. 23, 2026), `cluster_id=11150135`, `docket_id=73277507` (with a field note that `snippet` was absent).
3. `mcp_courtlistener_search(type="o", court="ca6", case_name="Salter v. City of Detroit", fields=["caseName", "docketNumber", "dateFiled", "citation", "judge", "cluster_id", "docket_id"])`
   - Returned 1 result: *Aaron Salter v. City of Detroit, Mich.*, 133 F.4th 527, No. 22-1656 (6th Cir. Mar. 21, 2025), `cluster_id=10361064`, `docket_id=67517990`.
4. `mcp_courtlistener_search(type="o", court="ca6", case_name="Cotton v. Hughes", fields=["caseName", "docketNumber", "dateFiled", "citation", "judge", "cluster_id", "docket_id"])`
   - Returned 0 results.
5. `mcp_courtlistener_call_endpoint(endpoint_id="opinions", query={"cluster": 11150135, "fields": ["id", "type", "author_str", "per_curiam"]})`
   - Returned 1 opinion metadata record for *Olsen v. Salter* (`cluster=11150135`): `id=11696460`, `type="020lead"`, `author_str=""`, `per_curiam=false` (no separate dissenting or statement opinion records attached to the cluster).
6. `mcp_courtlistener_search(type="o", court="ca6", case_name="Clark v. Louisville", fields=["caseName", "docketNumber", "dateFiled", "citation", "judge", "cluster_id"])`
   - Returned 1 result: *Jeffrey Clark v. Louisville-Jefferson Cnty. Metro Gov't*, 130 F.4th 571, No. 24-5061 (6th Cir. Mar. 7, 2025), `cluster_id=10352228`.
7. `mcp_courtlistener_search(type="o", citation="176 F.4th 886", fields=["caseName", "docketNumber", "dateFiled", "citation", "judge", "cluster_id"])`
   - Returned 0 results.
8. `mcp_courtlistener_read_document(opinion_id=11696460)`
   - Returned `"No text is available for this document."` (confirming the summary order entry in *Olsen v. Salter* carried no opinion text).
9. `mcp_courtlistener_search(type="o", court="ca6", party_name="Hughes", q="Cotton Moldowan")`
   - Failed validation (`party_name` is only valid for RECAP search types `r`, `rd`, `d`, not opinion search `o`).
10. `mcp_courtlistener_search(type="o", court="scotus", case_name="Hughes v. Cotton", fields=["caseName", "docketNumber", "dateFiled", "citation", "cluster_id"])`
    - Returned 0 results.
11. `mcp_courtlistener_call_endpoint(endpoint_id="dockets", query={"id": 69438853, "fields": ["id", "case_name", "docket_number", "date_filed", "date_terminated"]})`
    - Returned Sixth Circuit docket metadata for *Alexandre Ansari v. Moises Jimenez* (`id=69438853`, `docket_number="24-1743"`, `date_filed="2024-09-05"`, `date_terminated="2026-05-14"`), confirming termination on the panel decision date without rehearing en banc proceedings.
12. `mcp_courtlistener_search(type="o", court="ca6", case_name="Cotton v. Hughes", q="Moldowan", fields=["caseName", "docketNumber", "dateFiled", "citation", "judge", "cluster_id"])`
    - Returned 0 results.
13. `mcp_courtlistener_search(type="o", court="scotus", q=""Louisville-Jefferson" OR "Cotton v. Hughes" OR "Hughes v. Cotton"", fields=["caseName", "docketNumber", "dateFiled", "citation", "cluster_id"])`
    - Returned 1 historical result (*Paul v. Davis*, 424 U.S. 693 (1976)); no modern cert disposition for *Clark* or *Cotton*.
14. `mcp_courtlistener_search(type="o", court="ca6", q="Moldowan", filed_after="2026-05-18", filed_before="2026-05-28", fields=["caseName", "docketNumber", "dateFiled", "citation", "judge"])`
    - Returned 0 results.

## 3. Web Searches

None attempted.
