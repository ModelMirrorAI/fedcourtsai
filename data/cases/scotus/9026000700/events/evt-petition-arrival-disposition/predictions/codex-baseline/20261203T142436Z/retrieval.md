The companion docket numbers came from pp. 8–9 of the provisioned Third Circuit opinion.

| Corpus command | Transfer reported | Result |
| --- | --- | --- |
| `uv run fedcourts query --help` | No transfer | Read the docket-number lookup syntax. |
| `uv run fedcourts query --court scotus --docket-number 26-43` | `ranged corpus reads: 21 GET(s), 5505024 byte(s)` | *Buenrostro-Mendez*, distributed once for September 28. The row showed no disposition. |
| `uv run fedcourts query --court scotus --docket-number 26-104` | `ranged corpus reads: 0 GET(s), 0 byte(s)` | *Rhoney v. Barbosa da Cunha*, certiorari granted October 1. |
| `uv run fedcourts query --court scotus --docket-number 25-1415` | `ranged corpus reads: 1 GET(s), 262144 byte(s)` | *Putra v. Lopez-Campos*, one distribution for September 28, with no disposition recorded. |

- Consulted the committed `metrics/statpack.md` for the modern cert, circuit, relist, CVSG, amicus and per-Term tables. Checked the matching sal-v10 federal rows in `metrics/statpack.json` against the frozen anchor.
- Read the Court's *Putra* docket once. It confirmed distribution for September 28. [Docket 25-1415](https://www.supremecourt.gov/docket/docketfiles/html/public/25-1415.html)
- Read the Court's *Rhoney* docket twice. The first extraction found the filings. The second included the October 1 grant, merits briefing schedule and November 30 government merits filing. [Docket 26-104](https://www.supremecourt.gov/docket/docketfiles/html/public/26-104.html)
- Fetched the *Rhoney* question-presented PDF twice. The initial pipe to `uv run fedcourts pdf-text /dev/stdin` failed because the tool required a file. The second fetch used an in-memory file, and the tool extracted the single statutory question. [Questions presented](https://www.supremecourt.gov/qp/26-00104qp.pdf)
- Tried the DOJ brief page for *Mullin v. Buele Morocho* (HTTP 404) and the DOJ briefs index filtered for Buele Morocho (HTTP 403). The unfiltered index opened and listed the *Padula* petition. [Attempted case page](https://www.justice.gov/osg/brief/mullin-v-buele-morocho) · [Filtered index](https://www.justice.gov/osg/supreme-court-briefs?search_api_fulltext=Buele%20Morocho) · [Briefs index](https://www.justice.gov/osg/supreme-court-briefs)
- Opened the *Padula* brief page and then its linked PDF. The petition asks the Court to hold that case for *Rhoney* and dispose of it in light of the decision. [Brief page](https://www.justice.gov/osg/brief/padula-v-cirrus-rojas) · [Petition](https://www.justice.gov/sites/default/files/2026-11/cirrus_rojas_final.pdf)
