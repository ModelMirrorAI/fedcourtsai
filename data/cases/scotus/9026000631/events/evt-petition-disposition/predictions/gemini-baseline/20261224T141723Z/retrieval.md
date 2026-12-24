# Retrieval Log

Mode: `forward` (`decided_before: null`, `cutoff: null`, snapshot `2026-12-24.json`). No lookup queried the subject case (`scotus/9026000631` / No. 26-631, *Robison v. Collins*) for its own disposition or external forecasts.

## Corpus CLI (`fedcourts`) Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000631" --event "evt-petition-disposition" --role predictor`
   - Ranged reads: none.
   - Result: resolved `case_id = scotus/9026000631`, `corpus = corpus/corpus.db`, `event = data/cases/scotus/9026000631/events/evt-petition-disposition/event.yaml`.
2. `uv run fedcourts query --court scotus --q "Crews" --limit 20`
   - Ranged reads: none.
   - Result: CLI usage error (`No such option: --q`; `fedcourts query` accepts structured flags rather than free-text `--q`).
3. `uv run fedcourts query --court scotus --originating-court cafc --resolved-only --limit 30`
   - Ranged reads: none.
   - Result: CLI usage error (`No such option: --originating-court`).
4. `uv run fedcourts query --court scotus --docket-number 23-137 --full`
   - Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: 1 row (`scotus/72479681`, *Yvonne Crews v. Denis R. McDonough, Secretary of Veterans Affairs*, No. 23-137, originating from `cafc` No. 2021-2030; filed `2023-08-15`, `response_filed_at: null`, `distribution_count: 1`, `disposition: denied` on `2023-10-10`).
5. `uv run fedcourts query --court scotus --merits-judgment any --case-name McDonough --limit 10`
   - Stderr: `ranged corpus reads: 119 GET(s), 31195136 byte(s)`
   - Result: returned prior SCOTUS merits decisions involving VA Secretary McDonough (*George v. McDonough*, *Arellano v. McDonough*, *Rudisill v. McDonough*).
6. `uv run fedcourts query --court scotus --merits-judgment any --case-name Collins --limit 10`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from cached pages in the combined command).
   - Result: returned *Bufkin v. Collins* (decided March 2025); no open merits judgment pending against Secretary Collins.
7. `uv run fedcourts query --court scotus --disposition granted --include-open --era 2020s --limit 25`
   - Stderr: `ranged corpus reads: 43 GET(s), 11272192 byte(s)`
   - Result: returned 25 recent OT2026/2020s granted SCOTUS cases; confirmed no currently pending granted merits case involves the Secretary of Veterans Affairs or 38 U.S.C. §§ 5109A, 5121, or 7292.
8. `for dn in 25-1196 25-1123 26-150 26-284 26-309 26-617; do uv run fedcourts query --court scotus --docket-number "$dn" --include-open; done`
   - Stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)` on `25-1196`, and `ranged corpus reads: 0 GET(s), 0 byte(s)` on each of `25-1123`, `26-150`, `26-284`, `26-309`, and `26-617`.
   - Result: confirmed five recent 2026 VA cert petitions (`25-1196` *McKinney*, `25-1123` *Steele* [2 amici], `26-150` *Lopez*, `26-284` *Kernz* [3 amici], `26-309` *Cantu*) were all denied after 1 distribution (`distribution_count: 1`), and `26-617` (*Willie Williams v. Collins*) is an unrelated pro se petition from CAFC No. 2026-2262 also distributed for `2027-01-08`.

## CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="scotus", q=""5109A" OR "Haines v. West" OR "Crews v. McDonough"", fields=["caseName", "citation", "dateFiled", "judge", "cluster_id", "opinions"], num_results=10)`
   - Result: 7 matches, including the cert denial orders in *Haines v. West*, 526 U.S. 1016 (1999) (`Certiorari denied.`), and *George v. McDonough*, 596 U.S. 740 (2022).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Crews v. McDonough", fields=["caseName", "citation", "dateFiled", "judge", "docketNumber", "cluster_id"], num_results=10)`
   - Result: 1 match (*Yvonne Crews v. Denis R. McDonough*, No. 23-137, 144 S. Ct. 286, filed `2023-10-10`, `cluster_id: 11440296`, `judge: ""`).
3. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=11440296, fields=["id", "case_name", "date_filed", "judges", "sub_opinions"])`
   - Result: cluster `11440296` (*Yvonne Crews v. Denis R. McDonough*, `2023-10-10`) carries `judges: ""` and a single sub-opinion (`12124404`), confirming no separate dissent or statement was filed on the cert denial.
4. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2024-01-01", q=""Veterans" AND ("5109A" OR "5121" OR "7292" OR "Collins" OR "McDonough")", fields=["caseName", "citation", "dateFiled", "judge", "docketNumber", "cluster_id"], num_results=15)`
   - Result: 47 matches, showing *Rudisill v. McDonough*, 601 U.S. 294 (2024), *Bufkin v. Collins*, 604 U.S. 369 (2025), and routine cert denials in veterans cases.
5. `mcp_courtlistener_read_document(opinion_id=12124404)`
   - Result: `"No text is available for this document."` (stub order-list entry for *Crews v. McDonough* cert denial).
6. `mcp_courtlistener_search(type="o", court="cafc", case_name="Crews v. McDonough", fields=["caseName", "citation", "dateFiled", "judge", "cluster_id", "opinions"], num_results=5)`
   - Result: 2 matches for *Crews v. McDonough*, 63 F.4th 37 (Fed. Cir. Mar. 16, 2023) (panel: Hughes, Mayer, Reyna).
7. `mcp_courtlistener_search(type="d", court="scotus", filed_after="2026-01-01", q=""Secretary of Veterans Affairs" -Robison -"26-631"", fields=["caseName", "docketNumber", "dateFiled"], num_results=15)`
   - Result: 40 SCOTUS dockets naming the Secretary of Veterans Affairs (explicitly excluding *Robison* / `26-631`), used to cross-check recent 2026 VA cert petitions in `fedcourts query` above.

## Web Searches

None attempted.
