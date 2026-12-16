# Retrieval record

## Local and corpus tools

- `uv run fedcourts paths --court scotus --docket 9026000096 --event evt-order-judgment --role predictor` identified the case, corpus and event paths.
- `uv run fedcourts query --help` displayed the structured filters and timing options.
- `uv run fedcourts query --court scotus --citation '601 U.S. 42' --limit 1` returned no rows and warned of sparse citation coverage. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2025 --limit 3` returned RiseandShine, Monsanto and Hikma grants with masked merits results. None supplied a useful comparison. `ranged corpus reads: 81 GET(s), 21233664 byte(s)`
- Read the merits and complete-lineup sections of `metrics/statpack.md`, the corresponding methodology and authorship notes in `metrics/README.md`, and pooled the prior rows in `metrics/statpack.json` for merits, justice_votes and authorship.

## Web search

- `web_search` for “FY 2027 NDAA final December 2026 conference Simplot Idaho land exchange section 1091 ratification Fort Hall” was cancelled because interactive approval was unavailable in exec mode. No results.

## CourtListener MCP

Each search used `type=o`, `court=scotus`, the case name and filing date filters shown below. Each numbered opinion read used `read_document(opinion_id=…)`. The returned texts were inspected for the relevant passages.

| Search case_name | filed_after | filed_before | num_results | Result |
| --- | --- | --- | --- | --- |
| Kirtz | 2024-01-01 | 2024-04-01 | 1 | USDA v. Kirtz, 11066703 |
| Exxon Mobil | 2026-06-01 | 2026-07-01 | 3 | Exxon Mobil v. Corporación Cimex, lead 11554350 and dissent |
| Herrera | 2019-05-01 | 2019-06-01 | 3 | Herrera v. Wyoming, 4398533, and an unrelated Herrera |
| Radzanower | 1976-01-01 | 1976-12-31 | 3 | Radzanower v. Touche Ross, combined 109466 |
| Arizona v. Navajo Nation | 2023-06-01 | 2023-07-01 | 3 | Two records for the case, including 10516270 |
| Cowpasture | 2020-06-01 | 2020-07-01 | 3 | Forest Service v. Cowpasture, 4541343 |
| Seven County | 2025-05-01 | 2025-06-30 | 3 | Two records for Seven County v. Eagle County, including 11243435 |
| San Carlos Apache | 2024-06-01 | 2024-07-01 | 3 | Two records for Becerra v. San Carlos Apache Tribe, including 11066673 |

| Opinion ID | Read result |
| --- | --- |
| 11554350 | Exxon Mobil majority on express indications of an exception and implied repeal |
| 4398533 | Herrera on the agreed termination of treaty rights |
| 10516270 | Navajo Nation opinion and vote lineup |
| 109466 | Radzanower on specific venue rules and statutory coexistence |
| 11066703 | Kirtz on complementary statutes |
| 11595805 | Bumatay panel dissent from the provisioned lower-court docket ID list, including the alternative grounds |
| 11243435 | HTTP 429 on first attempt |
| 4541343 | Cowpasture on land-use authority, reversal and remand |
| 11066673 | HTTP 429 on first attempt |
| 11243435 | Retry succeeded, Seven County opinion on environmental review and lineup |
| 11066673 | Retry succeeded, San Carlos Apache opinion and lineup |
