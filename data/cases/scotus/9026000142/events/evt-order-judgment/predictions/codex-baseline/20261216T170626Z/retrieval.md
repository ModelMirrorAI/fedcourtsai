## Local references

* `uv run fedcourts paths --court scotus --docket 9026000142 --event evt-order-judgment --role predictor` confirmed the event path.
* Read the prediction contract and schemas, the staged record, the merits and complete-lineup sections of `metrics/statpack.md`, and the merits baseline cautions in `metrics/README.md`. Pooled the prior-Term rows in `metrics/statpack.json` for merits, Justice votes, pairwise agreement and authorship.
* `uv run fedcourts query --help` listed filters and citation coverage limitations.
* `uv run fedcourts query --court scotus --citation '549 U.S. 225' --citation '515 U.S. 417' --limit 2` returned no rows. The coverage note reported only 195 SCOTUS rows with citations. I used CourtListener for the authorities.
  `ranged corpus reads: 10 GET(s), 2621440 byte(s)`

## CourtListener MCP

Each search used opinion type `o`, one result, and the fields caseName, dateFiled, opinions and cluster_id. Each read used `read_document` with the indicated opinion ID. I examined the relevant portions of the returned texts.

| Call | Result |
| --- | --- |
| search, scotus, 515 U.S. 417 | Gutierrez de Martinez v. Lamagno, 1995 |
| search, scotus, 549 U.S. 225 | Osborn v. Haley, 2007 |
| search, scotus, 603 U.S. 593 | Trump v. United States, 2024 |
| read_document 9433180 | Lamagno on judicial review and the separate removal and substitution provisions |
| read_document 9435129 | Osborn on the federal forum, disputed scope facts and early resolution |
| read_document 11066626 | Trump criminal immunity opinion, lineup and discussion of public communications |
| read_document 11552680 | April 29, 2026 Second Circuit rehearing denial and concurrence adopting Judge Chin’s statement |
| read_document 11552681 | Judge Menashi’s rehearing dissent on waiver, timing and the scope of presidential duties |
| search, dc, 292 A.3d 220 | Trump v. Carroll, 2023 certified question |
| search, ca7, 21 F.3d 198 | Sullivan v. United States, 1994 |
| search, scotus, 579 U.S. 40 | Dietz v. Bouldin, 2016 |
| read_document 11824201 | D.C. Court of Appeals on mixed purposes and factfinding for press statements |
| read_document 667209 | Seventh Circuit treatment of delayed invocation in a federal filing |
| read_document 3211503 | Dietz on the limits of inherent case management power |

No web searches.
