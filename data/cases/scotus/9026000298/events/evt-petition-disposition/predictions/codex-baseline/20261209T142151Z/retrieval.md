I read the committed `metrics/statpack.md` tables on modern discretionary petitions, originating circuit, relists, CVSGs, amici, Terms and sal-v10 bands. The two case-specific reference rates came from the provisioned `context.json`.

| Corpus command | Result |
| --- | --- |
| `uv run fedcourts paths --court scotus --docket 9026000298 --event evt-petition-disposition --role predictor` | Resolved the event path. |
| `uv run fedcourts query --help` | Listed the available filters. |
| `uv run fedcourts query --court scotus --citation '531 U.S. 457' --limit 2` | No rows. The CLI reported sparse citation coverage. `ranged corpus reads: 10 GET(s), 2621440 byte(s)` |
| `uv run fedcourts query --court scotus --docket-number 14-47 --limit 1` | Returned a D.C. Circuit-origin docket row with no disposition or opinion. I used the published *Michigan* opinion for the legal point. `ranged corpus reads: 767 GET(s), 201064448 byte(s)` |

**CourtListener MCP**

1. Searched opinions in `scotus` for citation `531 U.S. 457`, requesting one result. The first result identified the *Whitman* cluster 118410 and lead opinion 9434047.
2. Searched opinion 9434047 for “unambiguously bars.” One match gave the Court’s holding at page 471 on costs in setting a national standard.
3. Searched opinions in `scotus` for citation `576 U.S. 743`, requesting one result. The first result identified the *Michigan* cluster 2959748 and lead opinion 9812709.
4. Searched opinion 9812709 for “initial decision to regulate.” Six passages addressed the cost inquiry under the “appropriate and necessary” standard for power plants.

**Filings retrieved directly from the snapshot’s document links**

- Retrieved the October 2 brief filed in both cases and read it with `uv run fedcourts pdf-text` (34 pages). The Solicitor General framed two questions and requested grants of both petitions. [Brief for the federal respondents in support of petitioners](https://www.supremecourt.gov/DocketPDF/26/26-298/428387/20261002190129901_Kentucky_Chamber_cert_response.pdf)
- Retrieved the November 30 motion and read it with `uv run fedcourts pdf-text` (4 pages). Only the two named Arizona legislators seek dismissal. The motion lists the other petitioners who will continue. [Motion under Rule 46.2](https://www.supremecourt.gov/DocketPDF/26/26-298/434027/20261130142010226_Motion%20to%20Dismiss%20President%20and%20Speaker%20Only.pdf)
