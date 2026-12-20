# Retrieval Log

All lookups attempted beyond the provisioned case files under `data/cases/scotus/9026000298/` and the committed `metrics/statpack.md`:

## 1. `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000298" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Result: Resolved `case_id = scotus/9026000298`, `corpus = corpus/corpus.db`, `event = data/cases/scotus/9026000298/events/evt-petition-disposition/event.yaml`, and printed CLI flags for `fedcourts query`.
2. `uv run fedcourts query --stage cert --query "Brief of Federal Respondents in support" --limit 20` (attempted in chained shell call with `--party "Environmental Protection Agency"`)
   - Result: Failed with CLI option error (`No such option: --stage`) and printed the full structured filter help message for `fedcourts query`.
3. Chained `fedcourts query` lookup on historical companion Clean Air Act cert petitions (*West Virginia v. EPA*, Nos. 20-1530, 20-1531, 20-1778, 20-1780) and recent 2020s SCOTUS cert grants:
   - Commands:
     - `uv run fedcourts query --court scotus --docket-number 20-1530`
     - `uv run fedcourts query --court scotus --docket-number 20-1531`
     - `uv run fedcourts query --court scotus --docket-number 20-1778`
     - `uv run fedcourts query --court scotus --docket-number 20-1780`
     - `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Stderr read stats printed: `ranged corpus reads: 21 GET(s), 5505024 byte(s)` (first query; subsequent invocations in the same command accessed the ranged corpus backend similarly).
   - Result: Returned corpus records confirming that all four *West Virginia v. EPA* companion petitions (state and industry dockets 20-1530, 20-1531, 20-1778, and 20-1780) received `disposition: "granted"` on `2021-10-29`, plus 10 resolved 2020s SCOTUS `granted` rows for context.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `citation="113 F.4th 751"`, `fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id", "opinions"]`)
   - Result: Returned 1 match (`query_id: "995b6e50"`): *Apogee Coal Company v. OWCP*, 113 F.4th 751 (7th Cir. Aug. 19, 2024) (`cluster_id: 10045382`, `opinion_id: 11614366`, authored by Judge Scudder), cited in Petitioners' cert petition on the post-*Loper Bright* *Chenery* / statutory-interpretation question.
2. `mcp_courtlistener_search_document` (`opinion_id=11614366`, `query="Chenery"`, `snippet_size=400`)
   - Result: Returned `{"doc_type": "opinion", "doc_id": 11614366, "query": "Chenery", "error": "No text is available for this document."}`.

## 3. Web Lookups

1. `web_fetch` on `https://www.supremecourt.gov/DocketPDF/26/26-298/428387/20261002190129901_Kentucky_Chamber_cert_response.pdf` (the URL recorded on the provisioned `2026-12-09.json` docket snapshot for the October 2, 2026 `"Brief of Federal Respondents in support filed. VIDED."`)
   - Result: Returned empty output (raw PDF not extracted by `web_fetch`). No web searches were performed, and no external commentary or third-party forecasts were queried or encountered.
