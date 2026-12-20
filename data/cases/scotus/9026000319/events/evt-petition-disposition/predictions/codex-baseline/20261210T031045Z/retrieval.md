I used the committed `metrics/statpack.md` for the modern cert, originating-circuit, paid relist, invitation, outside-brief and salience-band tables.

**Corpus**

- `uv run fedcourts query --help` displayed the available filters. No transfer line.
- `uv run fedcourts query --court scotus --citation '606 U.S. 522' --limit 3` returned no rows. The CLI reported sparse citation coverage. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-581` returned *St. Mary Catholic Parish v. Roy*. Certiorari was granted April 20, 2026. The row last polled December 7 recorded merits briefing and no merits judgment. The argument date comes from the respondents’ opposition. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`

**CourtListener MCP**

- `search` for Second Circuit opinions named `Miller v. McDonald`, newest first, returned the March 2025 panel ruling, the June 2026 ruling on remand and the November 2026 rehearing order.
- `search` for West Virginia Supreme Court opinions on docket `25-836` returned zero matches.
- `search` for First Circuit opinions named `We the Patriots USA v. Makin` returned zero matches.
- `read_document` for the *Miller* remand opinion, ID 11560797, chunks 0 and 1 at 3,400 characters, returned no available text.
- `read_document` for the *Miller* rehearing order, ID 11530980, chunk 0 at 4,200 characters, confirmed rehearing was denied, with dissents written by Judges Park and Menashi and joined by Judge Bianco.
- `search` for First Circuit opinions named `Makin` filed after September 1, 2026 returned zero matches.
- `search` for Ninth Circuit opinions named `Bacon v. Woodward` filed after January 1, 2024 returned the June 18, 2024 decision.
- `read_document` for *Miller*, ID 11530980, chunks 1 and 2 at 4,200 characters, returned Judge Park’s account of the Supreme Court’s earlier remand, the panel’s subsequent holding and the facts of the Amish schools’ challenge.
- `search` for Supreme Court opinions named `Mahmoud v. Taylor` between June 26 and June 28, 2025 returned the June 27 opinion in two editions.
- `read_document` for the *Bacon* majority, ID 11629139, chunk 0 at 4,500 characters, returned no available text.
- `search_document` for `fact-intensive` in *Mahmoud*, ID 11243404, returned the majority’s discussion of the nature of the educational requirement and a dissenting reference to that discussion.
- `search` for `"neighboring" AND "Spokane"` in Ninth Circuit opinions named `Bacon v. Woodward` returned the same decision with introductory excerpts. I used the opposing briefs’ descriptions of the substitute firefighters.

**Web search**

- `"25-836" "Miranda" West Virginia December 2026 oral argument decision vaccination` was cancelled because interactive approval was unavailable. No results were returned.
