# Retrieval Log — `scotus/9026000651` (`evt-petition-disposition`)

Mode: `forward` (`record/context.json`). Zero web searches (`google_web_search` / `web_fetch`) were performed. All lookups beyond the provisioned case inputs (`event.yaml`, `record/context.json`, `record/snapshots/2026-12-04.json`, `record/documents/documents.json`, `record/documents/questions-presented.txt`, `record/documents/petition.txt`, and committed `metrics/statpack.md`, `metrics/statpack.json`, `metrics/amicus-line.json`, `metrics/claim-scores.json`) are listed below.

## 1. Corpus CLI Lookups (`fedcourts query` and `fedcourts open-events`)

1. **`uv run fedcourts query --court scotus --citation "605 U.S. 238" --citation "591 U.S. 732" --citation "494 U.S. 872" --limit 5`**
   - Transfer line: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: Empty row set with sparse-citation coverage note (`only 195 row(s) in scope (scotus) carry any reporter citation at all`).

2. **`uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`**
   - Transfer line: `ranged corpus reads: 4 GET(s), 1048576 byte(s)`
   - Result: Returned 5 recent 2020s SCOTUS cert denials (including `scotus/9026006246`, *Ricardo Gonzalez v. Florida*, et al.) for schema/signal reference.

3. **`uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5`**
   - Transfer line: Printed to stderr inside the combined shell invocation above (truncated in CLI display buffer; superseded by the `--limit 30` sweep below).
   - Result: Returned the 5 most recent 2020s SCOTUS cert grants.

4. **`uv run fedcourts open-events --court scotus --stage merits`** (and piped `--stage cert`)
   - Transfer line: None (CLI usage error: `No such option: --stage`).
   - Follow-up: Ran `uv run fedcourts open-events --help`, confirming `open-events` takes `--court` plus `--docket` or `--docket-number` for a single case rather than `--stage`.

5. **`uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 30`**
   - Transfer line: `ranged corpus reads: 28 GET(s), 7340032 byte(s)`
   - Result: Returned 30 recent SCOTUS cert grants (OT2025–OT2026, including *Robinhood Markets v. Sodha*, No. 25-944, and *Missionaries of Saint John the Baptist, Inc. v. Frederic*, No. 25-1131) to check whether any pending argued merits case presents a hold/GVR lead on church autonomy or clergy child-abuse reporting. None overlapped with this petition's questions.

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_search` (`type="o"`, `court="ariz"`, `filed_after="2026-07-01"`, `q=""13-3620" OR "Rodriguez-Ramirez" OR "Herrod""`, `num_results=10`)**
   - Result: 3 Arizona Supreme Court opinions returned (`query_id: 00cbaa33`): *Mario Rodriguez-Ramirez v. State of Arizona* (`CR-25-0157-PR`, `cluster_id: 10945969`, filed `2026-08-12`), *DOE v. THE CORPORATION* (`CV-25-0213-PR`, `cluster_id: 10936883`, filed `2026-07-30`), and *In Re Term of Parental Rights as to M.P.* (`CV-25-0173-PR`, `cluster_id: 10963789`, filed `2026-09-01`).

2. **`mcp_courtlistener_search` (`type="o"`, `filed_after="2024-01-01"`, `q=""clergy" "child abuse" "First Amendment" ("confidential" OR "confession")"`, `num_results=10`)**
   - Result: 3 opinions returned (`query_id: 184eea91`): *DOE v. THE CORPORATION* (Ariz. `2026-07-30`), *Mario Rodriguez-Ramirez v. State of Arizona* (Ariz. `2026-08-12`), and *State v. Price*, 320 Neb. 1 (Neb. `2025-10-03`). Confirmed absence of any federal circuit or out-of-state high-court conflict.

3. **`mcp_courtlistener_call_endpoint` (`endpoint_id="opinions"`, `query={"cluster": 10945969, "fields": ["id", "type", "author_str"]}`)**
   - Result: Returned opinion `id: 11413554` (`author_str: "James P. Beene"`, `type: "010combined"`) for *Mario Rodriguez-Ramirez v. State of Arizona*.

4. **`mcp_courtlistener_search_document` (`opinion_id=11413554`, `query="Doe"`, `snippet_size=400`)**
   - Result: Returned 18 matching snippets in *Rodriguez-Ramirez* (total 46,164 chars), including ¶ 22 expressly harmonizing *Rodriguez-Ramirez* with *Doe* rather than conflicting with it.

5. **`mcp_courtlistener_search` (`type="o"`, `court="ky"`, `q=""Missionaries of Saint John the Baptist""`, `num_results=3`)**
   - Result: 1 opinion returned (`query_id: 9ab95997`): *Missionaries of Saint John the Baptist, Inc. v. Joel Frederic* (`2024-SC-0006`, filed `2025-12-18`), confirming the granted Kentucky SCOTUS case (No. 25-1131) is an unrelated land-use dispute.

6. **`mcp_courtlistener_search` (`type="o"`, `filed_after="2025-01-01"`, `q="("Etienne" OR "clergy") "child abuse" "reporting" "First Amendment""`, `num_results=5`)**
   - Result: 2 opinions returned (`query_id: cba64298`): *DOE v. THE CORPORATION* (Ariz. `2026-07-30`) and *Mario Rodriguez-Ramirez v. State of Arizona* (Ariz. `2026-08-12`). Confirmed no published federal appellate ruling on recent mandatory clergy-reporting statutes (such as Washington's SB 5375).
