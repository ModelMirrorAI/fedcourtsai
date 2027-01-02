# Retrieval log

Provisioned inputs read: snapshot, context.json, event.yaml, questions-presented.txt, petition.txt (opening and statement), decision-below.txt (majority QI section, fn. 4, Newsom dissent), lower-court-docket.txt. Base rates: `metrics/statpack.md` (salience band table, relist cut, amicus cut).

Corpus:
- `uv run fedcourts query --help`
- `uv run fedcourts query --court scotus --disposition summary-reversal --limit 8` — output tail showed only `ranged corpus reads: 1160 GET(s), 303693824 byte(s)`; no rows seen in what I captured; not used.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — `ranged corpus reads: 2 GET(s), 524288 byte(s)`; returned recent granted rows unrelated to this question (e.g. Shoshone-Bannock, Carroll); not used.

CourtListener MCP:
- `search` opinions, scotus, "Zorn v. Linton" — returned Zorn v. Linton, 607 U.S. 568, filed 2026-03-23 (three cluster rows). Confirms the decision the petition cites exists.
- `search` opinions, ca8, "Stewart v. Garcia taser fence qualified immunity" — failed twice, HTTP 429 rate limit.
- `search_document` on Zorn opinions (ids 10813527, 11454503, 11074625) for "dissent" — first call all 429; second call: 10813527 429, 11454503 zero matches in 21,092 chars.

No web searches.
