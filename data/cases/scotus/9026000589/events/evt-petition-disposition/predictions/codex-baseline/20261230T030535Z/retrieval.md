# Research log

Used the provisioned record, the event definition and the committed metrics/statpack.md and metrics/statpack.json. The linked Citibank petition's docket came from record/related/26-594.json. No web searches.

## Local and corpus commands

- `uv run fedcourts paths --court scotus --docket 9026000589 --event evt-petition-disposition --role predictor` resolved the case, corpus and event paths.
- `uv run fedcourts query --help` returned the available filters.
- `uv run fedcourts query --court scotus --docket-number 26-210` returned *Trump v. Thakur*, denied November 16, 2026 after one distribution.
  - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2026 --limit 500` returned 500 rows. The local prior-Term docket-number screen retained 402 and the petitioner counsel screen found no matches under the clock. I drew no inference from that absence.
  - `ranged corpus reads: 302 GET(s), 79167488 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 500` returned 500 rows. The same docket screen retained 381. A broad surname screen on petitioner counsel returned 84 candidates including private litigants. Checked federal captions and distribution counts for examples of January grants. This grant-only sample cannot estimate grant odds.
  - `ranged corpus reads: 295 GET(s), 77332480 byte(s)`

## CourtListener MCP

Each search used opinion type. Each opinion ID below represents one separate read_document call. I reviewed relevant passages of the longer opinions.

| Search | Result |
| --- | --- |
| scotus, Department of Education v. California, 24A910 | Two records for the April 4, 2025 order |
| scotus, National Institutes of Health, 25A103 | No results with default status filters |
| scotus, American Public Health, August 19–23, 2025 | No results |
| scotus, NIH, August 19–23, 2025, all listed statuses | No results |
| scotus, August 20–22, 2025, date only | No results |
| ca4, Solutions in Hometown Connections | January 23, 2026 opinion, No. 25-1640 |
| ca9, Pacito, after January 1, 2026 | March 5 opinion, No. 25-1939 |
| ca9, Thakur, 25-4249 | Three results including May 26, 2026 opinion |
| scotus, exact phrase “Tucker Act”, August 1–September 30, 2025, all listed statuses | NIH, No. 25A103, three separate writings matched |
| scotus, National Institutes of Health, August 1–September 30, 2025, all listed statuses | HTTP 429, throttled |
| Same National Institutes of Health search retried | One result with all six opinion IDs, including order |

| Opinion ID | Material returned |
| --- | --- |
| 11243445 | *California* combined opinion, stay of contractual payment order and discussion of recovery risk |
| 11588628 | *Solutions* majority, request for restoration of funding and lack of independent statutory support |
| 11853022 | *Pacito*, Judge Lee's partial dissent on jurisdiction and funding |
| 12135242 | *Thakur*, Judge Christen's concurrence on parties without direct contracts |
| 11853020 | *Pacito* majority, cooperative agreements and absence of damages remedy |
| 12135241 | *Thakur* per curiam, separate treatment of form terminations and speech claims |
| 11810158 | *NIH*, Justice Jackson on interim resolution of the forum question |
| 11810156 | *NIH*, Justice Gorsuch on observance of prior stay reasoning |
| 11810157 | *NIH*, Justice Kavanaugh on contract claims, agency guidance and repayment |
| 11810153 | *NIH* order, partial stay for terminations and division over other relief |
| 11810154 | *NIH*, Justice Barrett on separating guidance from terminations |
| 11810155 | *NIH*, Chief Justice Roberts on linked remedies |
