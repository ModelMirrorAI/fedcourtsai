# Retrieval Log — `scotus/9026000568` (`evt-order-call-for-response-disposition`)

No retrieval of `scotus/9026000568` (`No. 26-568`)'s own post-cutoff docket or disposition was attempted on any channel. Below is every CLI and MCP lookup attempted beyond the provisioned files in `data/cases/scotus/9026000568/` and committed base rates in `metrics/statpack.md`:

## 1. Corpus CLI (`fedcourts`) Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000568" --event "evt-order-call-for-response-disposition" --role predictor && uv run fedcourts query --help`
   - Returned local path mapping and `fedcourts query` CLI usage documentation (no corpus read).
2. `uv run fedcourts query --court scotus --docket-number 26-104`
   - Transfer: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Returned 1 row: `scotus/9026000104`, *Philip L. Rhoney, Acting Director of the Buffalo Field Office of U.S. Immigration and Customs Enforcement v. Ricardo Aparecido Barbosa da Cunha* (`No. 26-104`, originating from CA2 `25-3141`, cert granted `2026-10-01`, pending on merits), confirming the lead granted case named in `record/same-question.json` and `petition.txt`.
3. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 10`
   - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned recent OT2026/2020s SCOTUS GVR priors (including `No. 25-1421` and SG GVR dockets).
4. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer: `ranged corpus reads: 41 GET(s), 10747904 byte(s)`
   - Returned recent OT2026/2020s SCOTUS granted priors (including `No. 25-944`).
5. `uv run fedcourts query --court scotus --docket-number 25-5`
   - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned `scotus/72610778`, *Markwayne Mullin, Secretary of Homeland Security, et al. v. Al Otro Lado, a California Corporation, et al.* (`No. 25-5`, `merits_decided: "2026-06-25"`, `merits_judgment: "reversed"`), cited by both majority and dissent in `decision-below.txt`.
6. `uv run fedcourts open-events --court scotus`
   - Failed with CLI argument error (`Name the case by exactly one of --docket and --docket-number.`); no corpus transfer.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="ca2", case_name="Barbosa da Cunha", fields=["caseName","citation","cluster_id","court_id","dateFiled","docketNumber","judge","opinions"], num_results=5)`
   - Succeeded (`query_id: be38c9fe`, `count: 2`): returned *Ricardo Aparecido Barbosa Da Cunha v. Joseph E. Freden*, `175 F.4th 61` (2d Cir. Apr. 28, 2026; Bianco, Cabranes, Nathan, JJ.) (`cluster_id: 11075723`) and the Second Circuit's September 25, 2026 en banc order (`cluster_id: 10983473`, `opinion_id: 11451136`).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Al Otro Lado", fields=["caseName","citation","cluster_id","court_id","dateFiled","docketNumber","judge","opinions"], num_results=5)`
   - Failed on first attempt with HTTP 429 rate-limit error (`Rate limit exceeded: 25/min. Expected available in 18 seconds.`).
3. `mcp_courtlistener_read_document(opinion_id=11451136, chunk_index=0, chunk_size=8000)`
   - Failed on first attempt with HTTP 429 rate-limit error (`Expected available in 3 seconds.`).
4. `mcp_courtlistener_read_document(opinion_id=11451136, chunk_index=0, chunk_size=10000, wait_for_previous=true)`
   - Failed schema check (`Additional properties are not allowed ('wait_for_previous' was unexpected)`).
5. `mcp_courtlistener_read_document(opinion_id=11451136, chunk_index=0, chunk_size=12000)`
   - Returned `{"doc_type": "opinion", "doc_id": 11451136, "error": "No text is available for this document."}`.
6. `mcp_courtlistener_search(type="o", court="scotus", case_name="Al Otro Lado", fields=["caseName","citation","cluster_id","court_id","dateFiled","docketNumber","judge","opinions"], num_results=5)` (retry)
   - Succeeded (`query_id: e3f5c6bd`, `count: 2`): returned *Mullin v. Al Otro Lado*, `146 S. Ct. 2079` (June 25, 2026; Alito, J., for a 6–3 Court, with concurrences/dissents snippets).
7. `mcp_courtlistener_read_document(opinion_id=11547574, chunk_index=[0,1,2,3], chunk_size=10000)`
   - Returned `{"doc_type": "opinion", "doc_id": 11547574, "error": "No text is available for this document."}`.
8. `mcp_courtlistener_read_document(opinion_id=11547575, chunk_index=0, chunk_size=10000)`
   - Returned `{"doc_type": "opinion", "doc_id": 11547575, "error": "No text is available for this document."}`.

## 3. Web Searches

None attempted.
