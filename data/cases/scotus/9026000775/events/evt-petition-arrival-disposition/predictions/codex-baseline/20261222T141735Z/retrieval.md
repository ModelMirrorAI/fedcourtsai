# Retrieval

I used the committed `metrics/statpack.md` cert tables and `metrics/statpack.json` Term rows for fee classes and the private petitioner pool. Local setup commands were `uv run fedcourts paths --court scotus --docket 9026000775 --event evt-petition-arrival-disposition --role predictor` to locate the event and `uv run fedcourts query --help` to check filters.

## Corpus

`uv run fedcourts query --court scotus --docket-number 19-1108` returned *DeRay Mckesson v. John Doe*, five distributions, no CVSG, GVR November 2, 2020.

`ranged corpus reads: 21 GET(s), 5505024 byte(s)`

## CourtListener MCP

Each row lists a separate `search` call for opinions and its corresponding `read_document` call by opinion ID. I inspected the relevant passages of the returned texts.

| Search terms | Court | Search result | Opinion ID read | Finding |
| --- | --- | --- | --- | --- |
| McKesson v. Doe, filed before 2021-01-01 | scotus | 592 U.S. 1 | 11565640 | Exceptional certification remand where state tort liability controlled whether a constitutional issue arose. |
| Town of Castle Rock v. Gonzales | scotus | 545 U.S. 748 | 9500037 | The Court distinguished probable cause from enforcement choice and questioned a property interest even assuming a mandate. |
| DeShaney v. Winnebago | scotus | 489 U.S. 189 | 9431570 | The duty rationale depended on state restraint of the victim. |
| Wyatt B. v. Kotek | ca9 | 146 F.4th 1267 | 11602246 | Oregon controlled the welfare of wards living at home. |
| Wooten v. Campbell | ca11 | 49 F.3d 696 | 70204 | The mother retained practical control despite agency legal custody. |
| Burella v. City of Philadelphia | ca3 | 501 F.3d 134 | 9857209 | Pennsylvania’s arrest provision did not confer a due process right to enforcement. |
| `"664A.6" AND ("mandatory arrest" OR "shall take" OR discretion)` | iowa, iowactapp | Schley v. Sioux County, July 3, 2024 | 10463912 | The court addressed authority to arrest without a warrant. |

The six caption searches requested up to three results each. The Iowa statute search requested up to eight and returned one.

## Web search

`websearch.web_search` for `site:supremecourt.gov "Kotek" "Wyatt B" wardship Oregon petition certiorari -Bellevue -Prichard` (four results requested) was cancelled because interactive approval was unavailable in exec mode. No results were returned.
