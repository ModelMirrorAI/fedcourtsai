# Retrieval log

I used `uv run fedcourts paths --court scotus --docket 9026000692 --event evt-petition-disposition --role predictor` to locate the event and `uv run fedcourts query --help` for the filter syntax. I read the modern cert, circuit, paid relist, CVSG, amicus, Term and sal-v10 tables in `metrics/statpack.md` and pooled the prior-Term fee classes in `metrics/statpack.json`.

## Corpus

`uv run fedcourts query --court scotus --merits-judgment any --case-name Zorn --limit 2`

`ranged corpus reads: 120 GET(s), 31457280 byte(s)`

The query returned *Zorn v. Linton*, No. 25-297, with ten distributions and a grant and reversal on March 23, 2026.

## CourtListener MCP

Each search used `search` with type `o`, the court and case name below, and a limit of three. Each numbered read used `read_document` with the listed opinion ID.

| Search | Court | Result |
| --- | --- | --- |
| Stewart v. Garcia | ca8 | June 5, 2025 lead and concurrence |
| Root v. Comstock | ca10, unpublished filter | January 14, 2026 order and judgment |
| Zorn v. Linton | scotus | Three records of the March 23, 2026 decision |
| Bradley v. Benton | ca11 | August 26, 2021 opinion |
| Tennessee v. Garner | scotus | March 27, 1985 decision plus two other results |
| Brosseau v. Haugen | scotus | December 13, 2004 decision |
| Kisela v. Hughes | scotus | April 2, 2018 decision |

| Opinion read | Result |
| --- | --- |
| 11610891 | *Stewart* on fence height, warnings and lack of notice in 2018 |
| 11240969 | *Root* on pleading deficiencies, flight and both force theories |
| 12141086 | *Zorn* per curiam on specificity and summary reversal |
| 11627031 | *Bradley* on the wall, *Garner* and obviousness |
| 9429990 | *Garner* lead opinion request throttled, HTTP 429 |
| 9434715 | *Brosseau* per curiam on specificity and later cases, including footnote 4 |
| 4260145 | *Kisela* request throttled, HTTP 429 |
| 12145183 | *Zorn* dissent request throttled, HTTP 429 |
| 9429990 | Second *Garner* lead opinion request throttled, HTTP 429 |
| 111397 | *Garner* combined text including the majority’s rule for deadly force against fleeing suspects |
| 12145183 | Successful second read of Justice Sotomayor’s *Zorn* dissent and its joiners |
| 4260145 | Successful second read of *Kisela*, including the immunity analysis and summary reversal |

No web searches.
