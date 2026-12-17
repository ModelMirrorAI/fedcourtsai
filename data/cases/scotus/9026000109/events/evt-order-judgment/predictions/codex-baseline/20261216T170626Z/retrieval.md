# Retrieval record

I used the provisioned record and the merits, vote and authorship sections of `metrics/statpack.md` and `metrics/statpack.json`, with the coverage notes in `metrics/README.md` and the consolidation note in `docs/decision-model.md`. Local path resolution used `uv run fedcourts paths --court scotus --docket 9026000109 --event evt-order-judgment --role predictor`.

## Corpus

- `uv run fedcourts query --help` returned filter and coverage guidance.
- `uv run fedcourts query --court scotus --citation '417 U.S. 535' --citation '287 U.S. 315' --citation '587 U.S. 329' --limit 3` returned no rows and a warning about sparse reporter citations.
  `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 17-532 --limit 1` returned *Herrera v. Wyoming*, vacated May 20, 2019, without an opinion body.
  `ranged corpus reads: 20 GET(s), 5242880 byte(s)`

## Web search

- `web_search` for `"Blackrock Land Exchange" 2027 NDAA Idaho text December 2026 ratification` was cancelled because interactive approval was unavailable. It returned no legislative information.

## CourtListener MCP

Each search requested one opinion result by case name, limited to SCOTUS unless indicated. Reads below used `read_document` by opinion ID. I reviewed relevant passages of the returned texts.

1. Search for `Exxon Mobil Corporación CIMEX` returned HTTP 429. I used the provisioned briefs and corpus while throttled.
2. Retrying the same search returned the June 23, 2026 decision, majority ID 11554350.
3. Read 11554350 for the standalone statutory exception and implied repeal analysis.
4. Search for `Radzanower` returned *Radzanower v. Touche Ross*, ID 109466.
5. Search for `Herrera v. Wyoming` returned the May 20, 2019 opinion. My display cut off the ID.
6. Repeated the Herrera search with a compact display and obtained ID 4398533.
7. Read 109466 for the specific venue rule and coexistence of statutes.
8. Read 11855300 from the staged lower-court docket references. It confirmed denial of rehearing.
9. Read 11855301 from the same references. Judge Collins discussed the 1926 Fort Hall law and uniform disposal procedures.
10. Read 4398533 for termination of conditional treaty rights.
11. D.C. Circuit search for `National Coal Association v. Hodel` returned the 1987 decision, including ID 492347.
12. Search for `Arizona v. Navajo Nation` returned ID 10516270.
13. Read 10516270 for the treaty arguments, authors and votes.
14. Read 492347 for the Mineral Leasing Act exception and parallel exchange authority.
15. Repeated the Exxon search with a compact display to identify the dissent, ID 11554351.
16. Read 11554351 for the dissent's treatment of distinct statutory requirements and its signatories.
