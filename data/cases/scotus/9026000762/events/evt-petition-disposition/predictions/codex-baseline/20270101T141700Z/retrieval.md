# Retrieval

I consulted the committed metrics/statpack.md cert tables and metrics/statpack.json Term, fee and band counts. I used no web searches.

## Corpus

- `uv run fedcourts paths --court scotus --docket 9026000762 --event evt-petition-disposition --role predictor` identified the case, corpus and event paths.
- `uv run fedcourts query --help` displayed the available filters.
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 3` returned three interim applications, which I excluded.
  `ranged corpus reads: 5 GET(s), 1114112 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 50` reached cert petitions. I inspected the first eight hyphenated dockets, including Almonor with one distribution and Federal Express with three. This denial-only sample illustrates variation in conference history and supplies no grant rate.
  `ranged corpus reads: 16 GET(s), 4194304 byte(s)`

## CourtListener MCP

Each row records one opinion search by court and case name and one read_document call for the selected opinion. I reviewed the relevant passages.

| Court | Search name and any filters | Opinion ID read | Result |
| --- | --- | --- | --- |
| ca9 | Zunum Aero | 11426044 | Published 2026 rehearing order on jurisdiction |
| ca9 | Krechman | 9519969 | Lead opinion on a trial judge’s credibility assessments |
| scotus | Neely Eby | 2764185 | 386 U.S. 317 on appellate power under Rule 50 |
| scotus | Weisgram | 118337 | 528 U.S. 440 on the effect of excluding evidence |
| scotus | Reeves Sanderson | 1087667 | 530 U.S. 133 on whole-record review and jury functions |
| ca9 | Zunum, unpublished, filed before 2025-08-20 | 11120567 | August 2025 memorandum on trade secret evidence |
| ca9 | Worlds of Wonder, filed after 1994-01-01 and before 1994-12-31 | 678564 | Conclusory expert evidence on summary judgment |
| ca5 | Wellogix Accenture | 867900 | Patent disclosure argument without patents in evidence |
| ca6 | Ford InterMotive | 11530724 | Expert evidence on reverse engineering |

Four further calls concerned the Federal Circuit proceedings below.

- RECAP search, cafc 25-1580, document 55, returned the May 18 rehearing petition entry with the document marked unavailable.
- RECAP search, cafc 25-1580, available only, returned opening briefs at entries 20, 21 and 25.
- read_document, RECAP 467033590, returned the corrected opening brief at entry 25. I checked its instrument-list theory.
- read_document, RECAP 467033582, returned Finger’s opening brief at entry 20. I checked his discussion of the instrument list and knowledge.
