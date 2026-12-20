I used the local `metrics/statpack.md` modern-cert, paid-segment relist, CVSG, amicus, and prior-Term salience tables. The event, December 7 snapshot, context, same-question index, document manifest, question presented, petition, and appendix came from the provisioned record. The same-question index returned zero matches at its threshold.

**Corpus**

- `uv run fedcourts paths --court scotus --docket 9026000519 --event evt-petition-disposition --role predictor` resolved the cell paths locally. `uv run fedcourts query --help` returned the filter documentation.
- `uv run fedcourts query --court scotus --citation '582 U.S. 98' --limit 1` returned no rows for *Packingham* and reported sparse reporter-citation coverage. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 15-1194 --limit 1` was attempted twice. The first attempt yielded before returning a row or transfer line to the reader. The repeat returned a North Carolina-origin docket row without opinion or disposition. Its transfer line was `ranged corpus reads: 766 GET(s), 200736768 byte(s)`.

**CourtListener MCP**

- Opinion search for `Cornelio v. Connecticut`, courts `ca2` and `ctd`, sorted by filing date, returned the September 14, 2023 district court record, 691 F. Supp. 3d 529.
- Opinion search in `ca6` for docket `25-1414` returned *John Doe A v. Gretchen Whitmer*, November 13, 2026. A second search with the same filters returned sibling opinion ID 11528927. A document search for `identifiers` in that opinion returned five passages, including the discussion of federal and Michigan registration rules. Reading chunk 0 (7,500 characters) gave the issues on appeal.
- Opinion search in `ca9` for `772 F.3d 563` returned *John Doe v. Kamala Harris*, November 18, 2014. The requested nested field `opinions.id` was unavailable. A second search using `sibling_ids` returned 2752606. A document search for `preliminary injunction` returned eleven passages confirming the posture and the panel’s approval of preliminary relief.
- Citation search in `ctd` for `691 F. Supp. 3d 529` returned *Cornelio* opinion IDs 10099166 and 11828539. Citation search in `ca2` for `32 F.4th 160` returned the April 26, 2022 appellate decision and IDs 6334904 and 11566890.
- Four individual document searches checked those records. Searching the district court IDs 10099166 and 11828539 for `enjoined` and the appellate IDs 6334904 and 11566890 for `plausibly` returned “No text is available for this document” on each call.

**Web search**

- The query `"Cornelio" "Connecticut" injunction "against" 2023 Judge Meyer internet identifiers enjoined enforcing plaintiff September 14` was refused because the web search tool required approval in a headless cell. It returned no search results.
