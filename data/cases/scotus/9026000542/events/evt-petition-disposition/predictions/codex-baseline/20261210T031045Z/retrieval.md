The committed `metrics/statpack.md` supplied the modern-cert, Fourth Circuit, paid relist, Solicitor General, amicus and prior-Term salience figures. Local setup included `uv run fedcourts paths --court scotus --docket 9026000542 --event evt-petition-disposition --role predictor` and `uv run fedcourts query --help`.

| Corpus lookup | Result | Reported transfer |
| --- | --- | --- |
| `uv run fedcourts query --court scotus --citation '531 U.S. 79' --limit 1` | No match. The CLI reported sparse citation coverage. | `ranged corpus reads: 10 GET(s), 2621440 byte(s)` |
| `uv run fedcourts query --court scotus --decided-before 2026 --disposition denied --limit 2` | Returned *GEO Group v. Nwauzor* and *Pheasant v. United States*. Neither supplied a comparable arbitration ruling. | `ranged corpus reads: 5 GET(s), 1310720 byte(s)` |

| CourtListener MCP call | Result and use |
| --- | --- |
| `search` opinions, SCOTUS, citation `531 U.S. 79`, first result | Returned an unrelated rehearing entry, *Wynter v. New York*. Disregarded. |
| `search` opinions, SCOTUS, citation `601 U.S. 472`, first result | Located *Smith v. Spizzirri*, opinion 11066680. |
| `search` opinions, Fourth Circuit, citation `173 F.4th 64`, first result | Located *Geneva Enterprises v. Chavez*, opinion 11815346. |
| `search` opinions, SCOTUS, party names “Green Tree Financial Corp Alabama v Randolph,” December 10–12, 2000 | Located *Green Tree Financial Corp.-Alabama v. Randolph*, cluster 118394, lead opinion 9434019. |
| `read_document` opinion 11066680 | Read *Smith* on a requested stay, federal supervision and the limits on interlocutory appeal. |
| `read_document` opinion 11815346 | No text available. For the panel’s use of *Geneva*, relied on the provisioned decision below. |
| `search_document` opinion 9434019, “stay” | Five matches, including *Green Tree*’s footnote 2 on the effect of a stay. |
| `search` opinions, Fourth Circuit, “Geneva Enterprises Chavez,” April 9–11, 2026 | Returned the same *Geneva* record and opening snippet. |
| `search` RECAP, N.D.W. Va. 3:24-cv-00061, document 31 | Entry described the employer’s motion to dismiss or alternatively compel arbitration. Filing unavailable. |
| `search` RECAP, same docket, document 32 | Entry identified the memorandum supporting that motion. Filing unavailable. |
| `search` RECAP, same docket, document 53 | Entry identified Hall’s opposition. Filing unavailable. |
