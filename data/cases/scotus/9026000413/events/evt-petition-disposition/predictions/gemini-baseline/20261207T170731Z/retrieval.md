# Retrieval Log

Mode: `forward` (`snapshot_date: 2026-12-07`, `decided_before: null`, `cutoff: null`). No lookup queried the disposition or forecasts of `scotus/9026000413` (`No. 26-413`).

## 1. Corpus CLI Lookups (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000413" --event "evt-petition-disposition" --role predictor`
   - Returned path mapping (`case_id: scotus/9026000413`, `corpus: corpus/corpus.db`, `event: data/cases/scotus/9026000413/events/evt-petition-disposition/event.yaml`).
2. `uv run fedcourts query --help`
   - Printed CLI usage and flags for `fedcourts query`.
3. `uv run fedcourts query --court scotus --docket-number 25-1383`
   - Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned 1 row: `scotus/73500284`, *Indian Harbor Insurance Company v. Town of Vinton, Louisiana* (`docket_number: "25-1383"`, `originating_court: "ca5"`, `distribution_count: 2`, `distributed_for_conference: "2026-11-06"`, `disposition: null`, counsel Shay Dvoretzky, Thomas More Flanagan, and amici Lori Daigle Barker and Shari L. Klevens).
4. `uv run fedcourts query --court scotus --docket-number 25-1427` (run once in initial batch and once standalone to inspect full output)
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 1 row: `scotus/73550516`, *Independent Specialty Insurance Company v. Apex Hospitality Group, L.L.C.* (`docket_number: "25-1427"`, `originating_court: "ca5"`, `distribution_count: 1`, `disposition: "dismissed"`, `date_decided: "2026-10-20"`).
5. `uv run fedcourts query --court scotus --citation "590 U.S. 432"` (run once in initial batch and once piped to `head -n 5`)
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 0 rows, with note explaining `--citation` matches only a case's own parallel cites across 195 SCOTUS rows carrying reporter citations.
6. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5` (run once in initial batch and once piped to `jq`)
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 5 rows: `scotus/73272488` (`25-1236`, *Abrams v. United States*), `scotus/73280982` (`25-944`, *Robinhood Markets, Inc. v. Sodha*), `scotus/9026000239` (`26-239`, *Mullin v. Refugee and Immigrant Center*), `scotus/9526000560` (`26A560`, *Mullin v. Friends of the Ruidosa Church*), `scotus/73520108` (`25-1408`, *Goldman Sachs Bank USA v. Brown*).
7. `uv run fedcourts query --court scotus --docket-number 26-507`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 1 row: `scotus/9026000507`, *Jump Trading, LLC, et al. v. Taewoo Kim, et al.* (`docket_number: "26-507"`, `originating_court: "ca7"`, `originating_docket_number: "25-1964"`, `date_filed: "2026-10-15"`, `distribution_count: 0`, `disposition: null`, counsel Roman Martinez V and Jordan Ari Goldstein).
8. `uv run fedcourts query --court scotus --docket-number 26-2`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 1 row: `scotus/9026000002`, *Independent Specialty Insurance Company, et al. v. Lower Cameron Hospital Service District, et al.* (`docket_number: "26-2"`, `originating_court: "ca5"`, `distribution_count: 1`, `disposition: "dismissed"`, `date_decided: "2026-10-26"`).
9. `uv run fedcourts query --court scotus --docket-number 26-53` (run once in batch with `26-2` and once piped to `jq`)
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 1 row: `scotus/9026000053`, *Indian Harbor Insurance Company, et al. v. One Lakeside Plaza, L.L.C.* (`docket_number: "26-53"`, `originating_court: "ca5"`, `distribution_count: 2`, `distributed_for_conference: "2026-11-06"`, `disposition: null`).
10. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --originating-court ca5 --limit 5`
    - Failed with CLI option error (`No such option: --originating-court`).
11. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 5`
    - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Returned 5 rows: `scotus/9026005378` (`26-5378`), `scotus/9026005401` (`26-5401`), `scotus/9026005444` (`26-5444`), `scotus/73538544` (`25-1421`), `scotus/9026005528` (`26-5528`).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type: "o"`, `case_name: "Kim v. Jump Trading"`, `num_results: 5`)
   - Returned 1 opinion cluster: *Taewoo Kim v. Jump Trading, LLC*, `cluster_id: 10947384`, `opinion_id: 11414970`, `court_id: "ca7"`, `dateFiled: "2026-08-13"`.
2. `mcp_courtlistener_search` (`type: "o"`, `case_name: "Town of Vinton v. Indian Harbor"`, `num_results: 5`)
   - Returned 1 opinion cluster: *Town of Vinton v. Indian Harbor*, `cluster_id: 10749397`, `opinion_id: 11215982`, `court_id: "ca5"`, `dateFiled: "2025-12-08"`.
3. `mcp_courtlistener_read_document` (`opinion_id: 11215982`)
   - Returned full text (21,528 chars) of the Fifth Circuit's published opinion in *Town of Vinton v. Indian Harbor Insurance Co.*, No. 24-30035 (consolidated with Nos. 24-30748 through 24-30757).
4. `mcp_courtlistener_read_document` (`opinion_id: 11414970`, `chunk_index: 0`, `chunk_size: 8000`)
   - Returned chunk 0 of *Taewoo Kim v. Jump Trading, LLC* (32,945 total chars), whose extracted PDF text had garbled custom-font character encoding.
5. `mcp_courtlistener_search` (`type: "o"`, `case_name: "Police Jury of Calcasieu Parish v. Indian Harbor"`, `num_results: 5`)
   - Returned 2 results: *Police Jury of Calcasieu Parish v. Indian Harbor Insurance Co.*, `395 So. 3d 717` (La. 2024-10-25, `cluster_id: 10161358`) and the Fifth Circuit follow-up decision.

## 3. Web Search and `supremecourt.gov` Docket Fetches

1. `mcp_websearch_web_search` (`query: 'site:supremecourt.gov "25-1383"'`, `max_results: 5`)
   - Returned `https://www.supremecourt.gov/docket/docketfiles/html/public/25-1383.html` and unrelated older filings containing "1383".
2. `mcp_websearch_web_search` (`query: 'site:supremecourt.gov "Jump Trading" OR "Calcasieu Parish"'`, `max_results: 5`)
   - Returned the `supremecourt.gov` PDF snippet of the petition in No. 26-413 (already provisioned in `petition.txt`) and an older 2023 stay exhibit (`23A364`).
3. `web_fetch` (`https://www.supremecourt.gov/docket/docketfiles/html/public/25-1383.html`)
   - Returned full docket metadata and proceedings for No. 25-1383 (*Indian Harbor Insurance Co. v. Town of Vinton*), showing CFR on July 27, 2026, BIO August 26, Reply September 9, distribution October 21 for the November 6, 2026 Conference, and `Rescheduled` on November 3, 2026.
4. `mcp_websearch_web_search` (`query: 'site:supremecourt.gov/DocketPDF/25/25-1383'`, `max_results: 5`)
   - Failed with error: `search provider answered HTTP 400`.
5. `mcp_websearch_web_search` (`query: 'site:supremecourt.gov "Taewoo Kim" OR "25-1964" OR "165 F.4th 907"'`, `max_results: 5`)
   - Returned the `supremecourt.gov` docket search result for No. 26-507 (*Jump Trading, LLC, et al. v. Taewoo Kim, et al.*, docketed October 15, 2026, from 7th Cir. No. 25-1964).
6. `mcp_websearch_web_search` (`query: 'site:supremecourt.gov "Police Jury of Calcasieu"'`, `max_results: 5`)
   - Returned `supremecourt.gov` PDFs for extension application `26A64` and related Fifth Circuit cert petitions No. `26-53` and No. `26-2`.
7. `web_fetch` (`https://www.supremecourt.gov/docket/docketfiles/html/public/26-507.html`)
   - Returned full docket metadata, counsel (Roman Martinez V / Jordan Ari Goldstein), and proceedings for No. 26-507 (*Jump Trading, LLC v. Taewoo Kim*), showing the November 3, 2026 order extending the BIO deadline in part to December 14, 2026.
8. `web_fetch` (`https://www.supremecourt.gov/docket/docketfiles/html/public/26-2.html` and `https://www.supremecourt.gov/docket/docketfiles/html/public/26-53.html`)
   - Returned full docket metadata and proceedings for No. 26-2 (*Independent Specialty Ins. Co. v. Lower Cameron Hospital Service District*, CFR July 28, 2026; Rule 46 dismissal October 26, 2026) and No. 26-53 (*Indian Harbor Ins. Co. v. One Lakeside Plaza, L.L.C.*, rescheduled).
9. `web_fetch` (`https://www.supremecourt.gov/docket/docketfiles/html/public/25-1427.html`)
   - Returned docket metadata and proceedings for No. 25-1427 (*Independent Specialty Ins. Co. v. Apex Hospitality Group*, CFR August 17, 2026; Rule 46 dismissal recorded in corpus October 20, 2026).
