# Retrieval log

Corpus (`uv run fedcourts query`):
- `--help` — read usage.
- `--court scotus --docket-number 26-426` (run twice) — DHS v. D.V.D. row: cert granted 2026-09-29, pending. `ranged corpus reads: 20 GET(s), 5242880 byte(s)`.
- `--court scotus --docket-number 25-966` — Department of Labor v. Sun Valley Orchards row. `ranged corpus reads: 1 GET(s), 262144 byte(s)`.
- `--court scotus --docket-number 24-413` — Department of Education v. Career Colleges: granted 2025-01-10, one distribution. `ranged corpus reads: 1 GET(s), 262144 byte(s)`.
- `--court scotus --disposition granted --era 2020s` — recent grants and their distribution counts (federal petitioners mostly at two distributions). `ranged corpus reads: 44 GET(s), 11534336 byte(s)`.
- `metrics/statpack.md` — salience band table (sal-v10) and relist-count cut.

Web search (`websearch` server):
- D.V.D. question presented — returned the Court's QP page: the vacatur question there is under 8 U.S.C. 1252(f)(1).
- Texas Medical Association / 26-491 petition — returned the petition and reply PDFs on supremecourt.gov and three news/explainer pages describing the filing; no forecast of the outcome appeared in the snippets and no page was opened.

CourtListener MCP:
- `search` (opinions, courts "ca5 ca6 cadc scotus") — failed: validation error, the court filter takes one id.
- `search` (opinions, scotus, "universal vacatur" "set aside", filed after 2023-01-01) — 3 results, all Corner Post, Inc. v. Board of Governors (2024). I did not read the opinion text; my characterisation of the Texas and Corner Post concurrences comes from the parties' briefs and general knowledge.
