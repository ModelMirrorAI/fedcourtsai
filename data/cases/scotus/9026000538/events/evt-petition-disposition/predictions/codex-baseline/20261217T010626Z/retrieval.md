# Sources consulted

I used the committed metrics/statpack.md cert tables and metrics/statpack.json for the Colorado court, fee classes and prior-Term salience counts. Local setup commands were `uv run fedcourts paths --court scotus --docket 9026000538 --event evt-petition-disposition --role predictor` to resolve the event path and `uv run fedcourts query --help` to inspect filters.

## Corpus

- `uv run fedcourts query --court scotus --citation '602 U.S. 680' --limit 2` returned no matches and warned of sparse reporter citations. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 22-915` returned United States v. Rahimi, granted June 30, 2023 after two distributions, reversed June 21, 2024. No opinion body was available on the row. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`

## CourtListener MCP

All searches used the opinion collection. The following list includes each request, grouped by authority.

- `search` for Rahimi, scotus, docket 22-915 returned the U.S. Reports text and revisions. `search_document` on 11066646 for “starts and stops” located the majority's express reservation of the second statutory alternative. A second `search_document` for “Thomas, J., dissenting” confirmed the separate opinion.
- `search` for Weinstein v. Bradford, scotus, returned 423 U.S. 147 and an earlier order. `search_document` on 109338 for “same complaining party” returned the two conditions for the repetition exception to mootness.
- `search` in colo for `"C.A.R. 21" "discretionary" "extraordinary"` returned People v. Sotade, 2025 CO 38. `search_document` on 11878033 for “discretionary” located a passage about records requests. A second `search_document` for “extraordinary” located the discussion of discretion and the limited Rule 21 remedy.
- `search` in colo for `"C.A.R. 21" "denial" "merits" "does not" "original jurisdiction"` returned State Farm v. Griggs and Villas at Highland Park among the results. The excerpts did not resolve the effect of a silent denial. Neither case was used.
- `search` for Adams v. Robertson, scotus, citation 520 U.S. 83 returned opinion 1088003. Separate `search_document` calls for “presume” and “pressed” each returned zero hits. `read_document` on 1088003, chunk 0 of size 11500, supplied the discussion of proper presentation of federal issues on review of state judgments.

No web searches.
