# Retrieval

- `uv run fedcourts paths --court scotus --docket 9026000815 --event evt-petition-arrival-disposition --role predictor` resolved the case and event paths.
- `uv run fedcourts query --help` returned the options for structured filters and the decision clock.
- Read the modern disposition, circuit, paid relist, CVSG, amicus, fee and salience tables in `metrics/statpack.md` and pooled prior fee classes in `metrics/statpack.json`.
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 3` returned Brumley (25-1360), GEO Group (25-828) and Pheasant (25-6911), with three, four and seven distributions respectively. The query reported `ranged corpus reads: 29 GET(s), 7405568 byte(s)`.
- CourtListener MCP `search` for opinions, court txwd, case name Smith, docket 5:25-cv-00101 (932d2fe4), returned no matches.
- Websearch MCP `web_search` for `site:supremecourt.gov/DocketPDF "26-815" "Douglas K. Smith" "petition"` was cancelled because interactive approval was unavailable in exec mode. No results were returned.
- CourtListener MCP `search` of RECAP for txwd 5:25-cv-00101 (75ceb510) found Smith v. Terry, docket 69589776. The displayed documents were unavailable.
- CourtListener MCP `call_endpoint` for docket-entries on 69589776 (4c92a3ec) returned dates and entry numbers through March 27, 2026, with blank descriptions.
- CourtListener MCP `search` of RECAP for txwd 5:25-cv-00101 with available_only set to true (a7b1706b) returned no matches.
