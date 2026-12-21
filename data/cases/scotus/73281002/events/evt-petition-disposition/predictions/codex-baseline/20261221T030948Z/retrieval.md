# Retrieval

The event, dated snapshot, documents, linked docket and conditioning data were provisioned. I also read the committed cert tables in `metrics/statpack.md` and pooled the prior-Term fee classes and high-band counts in `metrics/statpack.json`.

## Corpus

* `uv run fedcourts paths --court scotus --docket 73281002 --event evt-petition-disposition --role predictor` resolved the case and event paths. `uv run fedcourts query --help` supplied filter syntax. Neither printed a transfer line.
* `uv run fedcourts query --court scotus --merits-judgment any --case-name "Ritter" --limit 3` returned no matching judged row. `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
* `uv run fedcourts query --court scotus --docket-number 22-30` returned Ritter v. Migliori, GVR on October 11, 2022. `ranged corpus reads: 22 GET(s), 5767168 byte(s)`
* `uv run fedcourts query --court scotus --docket-number 24-363` returned Pennsylvania State Conference of the NAACP v. Schmidt, denied January 21, 2025. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
* `uv run fedcourts query --court scotus --docket-number 19-1257` returned Brnovich v. DNC, granted October 2, 2020, from appeal 18-15845. `ranged corpus reads: 0 GET(s), 0 byte(s)`
* `uv run fedcourts query --court scotus --docket-number 19-1258` returned Arizona Republican Party v. DNC, granted the same day from the same appeal. `ranged corpus reads: 0 GET(s), 0 byte(s)`

## CourtListener MCP

All searches used opinion type, case name and court, with up to five results.

1. `search` Baxter, pa, after 2025-01-01, newest first. Four January 17, 2025 entries, no later decision in results.
2. `search` Common Cause Indiana v. Lawson, ca7. October 23, 2020 poll-closing dispute, not the absentee deadline case.
3. `search` Tully v. Okeson, ca7. Two records for the August 15, 2023 decision.
4. `search` Ritter v. Migliori, scotus. October 11, 2022 order in 22-30.
5. `search` Common Cause, ca7, October 1–20, 2020, published and unpublished. Found two records for 20-2911.
6. `search` Ritter, scotus, May 1–July 1, 2022, including in-chambers and relating-to opinions. Found the stay dissent in 21A772.
7. `search` Center for Coalfield Justice, pa, after 2025-09-01. No matches.
8. `read_document` 9556024. Tully II declined to treat the preliminary ruling as binding and affirmed on other reasoning.
9. `read_document` 4576228. Common Cause applied rational-basis review and summarily reversed the deadline injunction.
10. `read_document` 12064961. Alito’s Ritter stay dissent, joined by Thomas and Gorsuch, discussed the federal materiality statute.
11. `read_document` 10783412. Baxter order granting limited review of the state constitutional and nonseverability issues.
12. `search` Coalfield, pa, after 2025-09-01, published, unpublished and unknown status. Three results for September 26, 2025.
13. `search` Crawford v. Marion County, scotus, January 1–June 1, 2008. Found 07-21.
14. `read_document` 12061793. HTTP 429, no opinion returned on first attempt.
15. `read_document` 12096225. Coalfield Justice majority on notice when a board segregates defective packets.
16. `read_document` 145813. Crawford combined opinions on voter ID, including Stevens and Scalia on review of modest burdens.
17. `read_document` 12061793, retry. Ritter order vacating and remanding for dismissal as moot.

## Web

`web_search` for `site:supremecourt.gov/DocketPDF/25/25-967/ Pennsylvania "question presented" "petition" mail ballot date February 11` (up to four results) was cancelled because interactive approval was unavailable. No results returned.
