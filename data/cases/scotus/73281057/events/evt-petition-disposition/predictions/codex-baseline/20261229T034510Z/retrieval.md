# Retrieval

## Local context and corpus

- `uv run fedcourts paths --court scotus --docket 73281057 --event evt-petition-disposition --role predictor` confirmed the case and event paths.
- Read `metrics/statpack.md` for modern cert dispositions, circuit, relist, CVSG, amicus, Term and salience tables. Used `metrics/statpack.json` for paid and reached counts in 2017–24.
- `uv run fedcourts query --help` returned the structured filters and date rules.
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2025 --limit 2` returned RiseandShine and Monsanto v. Durnell, each with a CVSG and three distributions.
  `ranged corpus reads: 87 GET(s), 22609920 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2025 --limit 200` returned 200 prior grant rows, including the first two. A local count found 15 with CVSG dates, of which four had two distributions, eight had three, two had four and one had five.
  `ranged corpus reads: 201 GET(s), 52494336 byte(s)`

## CourtListener MCP

Each search used opinion type o, three results maximum, and requested caseName, dateFiled, opinions and cluster_id. Each read below used read_document with the listed opinion ID. I reviewed relevant passages.

| Call | Result |
| --- | --- |
| search ca2, DoorDash, after 2026-01-01 | DoorDash v. City of New York, Aug. 5, 2026 |
| search ca9, Chamber of Commerce v. Sanchez, after 2026-01-01 | Chamber of Commerce v. Sanchez, Nov. 9, 2026 |
| search ca2, Amestoy, after 1996-01-01 | Two records of the dairy case and one unrelated result |
| search cadc, American Meat Institute, after 2014-06-01 | En banc decision of July 29, 2014 and separate opinions |
| read_document 9800650 | American Meat Institute majority on origin labeling |
| read_document 6940997 | Amestoy majority on consumer curiosity |
| read_document 11525577 | Sanchez returned no available text |
| read_document 11407610 | DoorDash on consent and less burdensome alternatives |
| read_document 11845099 | Judge Bea’s separate opinion below, identified from the staged docket, including the discussion of the 2025 rule |
| read_document 9800652 | Kavanaugh concurrence in American Meat Institute on circular interests |
| search scotus, Becerra, after 2018-06-20 and before 2018-07-01 | NIFLA and Livingwell |
| read_document 4288403 | NIFLA on the licensed notice and intermediate scrutiny |
| search ca1, Philip Morris v. Reilly, after 2002-01-01 and before 2003-01-01 | Two records of the en banc tobacco case |
| read_document 7015656 | Torruella lead opinion on compelled disclosure of ingredients |
| read_document 7015657 | Selya concurrence in the judgment on trade secret protection |

## Web search

`websearch.web_search` with maximum six results for `empirical Supreme Court CVSG "recommended" grant percentage follow recommendation certiorari solicitor general statistical study before:2025-01-01` was cancelled because interactive approval was unavailable in exec mode. No results were returned.
