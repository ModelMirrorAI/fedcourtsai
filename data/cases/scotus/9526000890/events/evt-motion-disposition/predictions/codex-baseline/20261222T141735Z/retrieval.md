# Retrieval record

## Local references and corpus

- `uv run fedcourts paths --court scotus --docket 9526000890 --event evt-motion-disposition --role predictor` resolved the case and event paths.
- Consulted the interim section and applicant table in `metrics/statpack.md` and pooled OT2016–2025 counts from `interim.terms` in `metrics/statpack.json`.
- `uv run fedcourts query --help` returned the available filters and cutoff rules.
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 20` returned 20 denials. No application numbers appeared in this small result.
  `ranged corpus reads: 37 GET(s), 9699328 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026-06-30 --limit 200` returned 200 denials, including seven substantive applications. California cases 25A1447 and 25A1429 showed no response request, referral or amicus entries. Ninth Circuit cases 25A1317 and 25A1319 showed referral without a request or amici.
  `ranged corpus reads: 34 GET(s), 8912896 byte(s)`

## CourtListener MCP

- `search` for opinions in `scotus` named Hollingsworth v. Perry filed before 2010-02-01 returned the stay decision at 558 U.S. 183.
- `search` for opinions in `ca9` named De Long v. Hennessey returned two records for 912 F.2d 1144.
- `search` for Dependency of M.R. in `arizctapp` with filed-after 2026-06-01 and filed-before 2026-06-03, published and unpublished included, returned no results. Used the appendix for the lower decision.
- `read_document(opinion_id=9413203)` returned Hollingsworth. Checked the stay standard at page 190.
- `read_document(opinion_id=8983812)` returned De Long. Checked the scope of the filing restriction and the grounds for vacatur.

No web searches.
