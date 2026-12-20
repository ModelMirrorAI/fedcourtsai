# Research log

Read the committed `metrics/statpack.md` cert tables and `metrics/statpack.json` for the CAAF origin row, fee classes and pooled prior-Term baseline. Local setup used `uv run fedcourts paths --court scotus --docket 9026000708 --event evt-petition-disposition --role predictor` to resolve paths and `uv run fedcourts query --help` for filters.

## Corpus

1. `uv run fedcourts query --court scotus --docket-number 25-6623` returned *Hamed Kian v. Florida*, granted June 15, 2026 after five distributions, merits briefing recorded.
   `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
2. `uv run fedcourts query --court scotus --docket-number 23-437` returned *Anthony A. Anderson v. United States*, CAAF No. 22-0193, one distribution and denial February 20, 2024.
   `ranged corpus reads: 1 GET(s), 262144 byte(s)`

## Web search

One `web_search` attempt for `site:supremecourt.gov Anderson United States court martial unanimity 2024 83 M.J. 291 docket` was cancelled because interactive approval was unavailable. No web results were used.

## CourtListener MCP

All searches were opinion searches. Each numbered item is one call.

1. Search *United States v. Anderson*, court `caaf`, filed after 2023-01-01 and before 2024-01-01. Invalid court code.
2. Repeat with `armfor`. HTTP 429.
3. Search *Ramos v. Louisiana*, `scotus`, filed after 2020-04-19 and before 2020-04-21. HTTP 429.
4. Repeat the *Anderson* date search with `armfor`. HTTP 429.
5. Search *United States v. Anderson*, `armfor`, docket 22-0193. HTTP 429.
6. Repeat docket search. Returned the June 29, 2023 opinion in 22-0193/AF and other matches.
7. Read opinion 12098523. HTTP 429.
8. Repeat the *Ramos* date search. HTTP 429.
9. Read opinion 12098523 again. Retrieved *Anderson*, including the pretrial motion, distinction between impartiality and unanimity and military due process analysis.
10. Repeat the *Ramos* date search. Two results. The first displayed snippet did not identify the lead text needed.
11. Repeat with docket 18-5924 and extract opinion IDs. Identified Justice Gorsuch's opinion 4526980 and separate writings.
12. Read opinion 4526980, chunks 0 and 1. Retrieved the Sixth Amendment framing and jury history in *Ramos*.
13. Search *Livingston v. Curtis*, `ca10`, docket 24-3128. No results returned.
14. Search *Livingston*, `ca10`, unpublished, filed after 2025-10-02 and before 2025-10-04. Found No. 24-3128.
15. Read opinion 11156798. The Tenth Circuit declined merits review of the military unanimity claim.
