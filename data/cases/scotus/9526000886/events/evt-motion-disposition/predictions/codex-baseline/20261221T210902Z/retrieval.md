# Retrieval

- `uv run fedcourts paths --court scotus --docket 9526000886 --event evt-motion-disposition --role predictor` confirmed the case and event paths.
- `uv run fedcourts query --help` supplied the available filters.
- Read the interim docket and applicant table in `metrics/statpack.md` and summed the 2016–2025 finer counts and signals in `metrics/statpack.json`.
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 4` returned four cert denials (Brumley, GEO Group, Pheasant and Keller). None was an interim analogue. `ranged corpus reads: 28 GET(s), 7340032 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 23A78` returned Epic Games v. Apple, a Ninth Circuit application denied after a response request, with no referral or amicus briefs. `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
- CourtListener MCP `search` for opinions with case name `AIG Baker` in ca11 in 2009 returned one case, 579 F.3d 1268, including opinion 78449.
- CourtListener MCP `search` for opinions with case name `Thai-Lao Lignite` in ca2 in 2017 returned two records dated July 20, including 864 F.3d 172, opinion 8414787.
- CourtListener MCP `search_document` for `abuse` in opinions 78449 and 8414787 returned six and eight matches respectively, locating the discretionary review discussions.
- CourtListener MCP `read_document` for 78449, chunks 2 and 3 of size 8000, showed the undisputed tax credit evidence and affirmance of partial relief.
- CourtListener MCP `read_document` for 8414787, chunks 0, 5 and 6 of size 8000, showed the Malaysian annulment and the provision governing relief when the underlying decision is vacated.
