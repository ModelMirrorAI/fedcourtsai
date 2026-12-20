I read the committed cert tables in `metrics/statpack.md`, including the federal band, circuit, relist, amicus and CVSG cuts. I ran `uv run fedcourts paths --court scotus --docket 9026000630 --event evt-order-call-for-response-disposition --role predictor` to resolve the cell, then `uv run fedcourts query --help` for the filter syntax.

**Corpus lookups**

| Command | Result | Transfer reported on stderr |
| --- | --- | --- |
| `uv run fedcourts query --court scotus --citation '583 U.S. 281' --decided-before 2026 --limit 2` | No row for *Jennings*. The service indicated sparse reporter-citation coverage. | `ranged corpus reads: 10 GET(s), 2621440 byte(s)` |
| `uv run fedcourts query --court scotus --era 2020s --disposition gvr --decided-before 2026 --limit 2` | Returned *Casarez* and *Roybal*, prior GVRs on unrelated issues. | `ranged corpus reads: 36 GET(s), 9371648 byte(s)` |
| `uv run fedcourts query --court scotus --docket-number 26-104` | *Rhoney v. Barbosa da Cunha*. Granted October 1, 2026. | `ranged corpus reads: 17 GET(s), 4456448 byte(s)` |
| `uv run fedcourts query --court scotus --docket-number 26-568` | *Quinones v. Rodriguez Vazquez*. One distribution, pending. | `ranged corpus reads: 0 GET(s), 0 byte(s)` |
| `uv run fedcourts query --court scotus --docket-number 26-572` | *Padula v. Cirrus Rojas*. One distribution, pending. | `ranged corpus reads: 0 GET(s), 0 byte(s)` |
| `uv run fedcourts query --court scotus --docket-number 26-43` | *Buenrostro-Mendez v. Blanche*. One distribution, pending. | `ranged corpus reads: 0 GET(s), 0 byte(s)` |

I located candidate numbers by searching local filenames for names cited below (no filename matches), then searching case event definitions for those names and reading matching petition-event captions. The matches included the four verified above, *Putra v. Lopez-Campos*, and an unrelated Rodriguez Vazquez caption.

**Web lookups**

- The websearch tool refused each of three searches because interactive approval was unavailable. No results were returned. The queries were `site:justice.gov/osg "Guerrero Orellana" "26-630" petition held`, `site:supremecourt.gov "Buenrostro-Mendez" "for oral argument" detention 2026`, and `site:supremecourt.gov detention bond "Raycraft" "Freden" November 2026 petition`.
- I requested the likely DOJ brief page. It returned HTTP 404. I read the DOJ briefs index twice to locate its filter. The first extraction found no relevant link and the second identified the text field. Filtered searches for “Guerrero Orellana” and “26-630” returned no results. “Orellana” returned only the unrelated *Urias-Orellana*. [Attempted brief URL](https://www.justice.gov/osg/brief/mullin-v-guerrero-orellana) · [DOJ index](https://www.justice.gov/osg/supreme-court-briefs)
- I checked the Court's granted-cases index and found the Term list links. I read the *Rhoney* docket three times to check its grant and briefing dates, read the chronology, and obtain the two brief URLs. I read the Court's one-page question presented with `fedcourts pdf-text`. It confirmed the issue and the grant date. [Index](https://www.supremecourt.gov/orders/grantednotedlists.aspx) · [Rhoney docket](https://www.supremecourt.gov/docket/docketfiles/html/public/26-104.html) · [Question presented](https://www.supremecourt.gov/qp/26-00104qp.pdf)
- I used `fedcourts pdf-text` to read excerpts from two filings in *Rhoney*. The government's November 30 merits brief explains its reliance on admission status. The respondent's cert-stage response confirms the interior arrest of a long-time resident and explains his reliance on § 1226(a). [Government's brief](https://www.supremecourt.gov/DocketPDF/26/26-104/434114/20261130215334271_26-104tsUnitedStates.pdf) · [Respondent's cert-stage response](https://www.supremecourt.gov/DocketPDF/26/26-104/428500/20261005150833296_395847_tst_BRIEF.pdf)
