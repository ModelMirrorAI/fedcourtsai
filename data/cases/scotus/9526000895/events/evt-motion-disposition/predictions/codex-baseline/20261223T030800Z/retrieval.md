# Retrieval

I read the interim section and applicant table in `metrics/statpack.md` and summed the OT2016–25 finer counts, applicant cuts and escalation counts in `metrics/statpack.json`.

## Local commands and corpus

- `uv run fedcourts paths --court scotus --docket 9526000895 --event evt-motion-disposition --role predictor` resolved the case and event paths.
- `uv run fedcourts query --help` displayed the filters. Neither setup command reported transfers.
- `uv run fedcourts query --court scotus --citation "520 U.S. 83" --limit 2` returned no matches for Adams and a sparse citation coverage notice.
  `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 21A8` returned Chrysafis v. Marks, granted after a response request and referral, with no opinion text.
  `ranged corpus reads: 21 GET(s), 5505024 byte(s)`

## CourtListener MCP

Each name search used the SCOTUS opinion collection and the indicated calendar year. Each document search used 550 characters of surrounding context.

| Call | Result |
| --- | --- |
| search, Adams v. Robertson, 1997 | One match, 520 U.S. 83 |
| search, Hollingsworth v. Perry, 2010 | Two matches, including the January stay decision at 558 U.S. 183 |
| search, Lee v. Kemna, 2002 | One match, 534 U.S. 362 |
| search, Mullane v. Central Hanover, 1950 | One match, 339 U.S. 306 |
| search_document, 9413203, “fair prospect” | Stay factors and equities in Hollingsworth |
| search_document, 1088003, “pressed” | No matches |
| search_document, 118478, “exorbitant” | Exceptional application of an otherwise adequate procedural rule in Lee |
| search_document, 104786, “reasonably calculated” | Notice standard and discussion of mailing in Mullane |
| search_document, 1088003, “properly presented” | Preservation requirement in Adams |
| search, Chrysafis v. Marks, 2021 | No matches |
| search, Chrysafis, 2021 | No matches |
| search, SCOTUS opinions, docket 21A8 | HTTP 502 |

## Web search MCP

Both calls were cancelled because interactive approval was unavailable. Neither returned results.

- `site:supremecourt.gov 21A8 Chrysafis Marks eviction right hearing order`
- `Georgia code 5-6-35 (a)(8) (a)(1) appeals discretionary applications set aside review superior courts Georgia`
