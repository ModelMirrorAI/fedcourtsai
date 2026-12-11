# Retrieval Log

Mode: `forward` (`DECIDED_BEFORE` unset; `cutoff: "2026-12-11"` bounds provisioned baseline only).

## 1. Corpus Tooling (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000742" --event "evt-petition-arrival-disposition" --role predictor`
   - Transfer line: none (`paths` helper).
   - Result: Resolved `case_id` (`scotus/9026000742`), corpus path, and `event.yaml` path.
2. `uv run fedcourts query --help`
   - Transfer line: none (`--help`).
   - Result: Printed structured filter CLI documentation.
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
   - Transfer line: `ranged corpus reads: 46 GET(s), 12058624 byte(s)`
   - Result: Returned 15 recent granted SCOTUS cert dockets in the 2020s era, notably surfacing `scotus/9026000104` (*Philip L. Rhoney, Acting Director of the Buffalo Field Office of U.S. Immigration and Customs Enforcement v. Ricardo Aparecido Barbosa da Cunha*, No. 26-104, cert granted `2026-10-01`).
4. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 15`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 15 recent 2020s SCOTUS GVR dockets showing recent cleanup GVR patterns.
5. `uv run fedcourts query --court scotus --era 2020s --attorney "D. John Sauer" --limit 50`
   - Transfer line: none (CLI usage error).
   - Result: Refused with `No such option: --attorney`.
6. `uv run fedcourts query --court scotus --era 2020s --originating-court ca4 --disposition gvr --limit 20`
   - Transfer line: none (CLI usage error).
   - Result: Refused with `No such option: --originating-court`.
7. `uv run fedcourts query --court scotus --docket-number 26-104 --include-open && uv run fedcourts query --court scotus --docket-number 25-1415 --include-open && uv run fedcourts query --court scotus --docket-number 26-43 --include-open`
   - Transfer lines:
     - `26-104`: `ranged corpus reads: 17 GET(s), 4456448 byte(s)` — returned *Rhoney v. Barbosa da Cunha* (`scotus/9026000104`, filed `2026-07-23`, granted `2026-10-01`).
     - `25-1415`: `ranged corpus reads: 0 GET(s), 0 byte(s)` — returned *Putra v. Lopez-Campos* (`scotus/9025001415`, CA6 sibling SG petition, open/held, distributed `2026-09-28`).
     - `26-43`: `ranged corpus reads: 0 GET(s), 0 byte(s)` — returned *Buenrostro-Mendez v. Blanche* (`scotus/9026000043`, CA5 sibling detainee petition, open/held, distributed `2026-09-28`).
8. `uv run fedcourts query --court scotus --docket-number 26-572 --include-open && uv run fedcourts query --court scotus --docket-number 26-568 --include-open`
   - Transfer lines:
     - `26-572`: `ranged corpus reads: 0 GET(s), 0 byte(s)` — returned *Padula v. Cirrus Rojas* (`scotus/9026000572`, CA7 SG hold petition filed `2026-10-29`, open, distributed `2026-12-04`).
     - `26-568`: `ranged corpus reads: 0 GET(s), 0 byte(s)` — returned *Quinones v. Rodriguez Vazquez* (`scotus/9026000568`, CA9 SG hold petition filed `2026-10-29`, open).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_get_endpoint_item(endpoint_id="dockets", item_id=72052515, fields=["id", "case_name", "docket_number", "date_filed", "date_terminated"])`
   - Result: Confirmed Fourth Circuit docket `25-7044` (*Oscar Lopez Garcia v. Robert Guadian*, filed `2025-12-17`, terminated `2026-09-10`).
2. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=10, query={"docket": 72052515, "fields": ["entry_number", "date_filed", "description"], "order_by": "-date_filed"})`
   - Result: Confirmed entries through `[82]` Published Authored Opinion (`2026-09-10`), `[83]` Judgment Order: Affirmed (`2026-09-10`), and `[84]` Mandate issued (`2026-11-02`), with no rehearing petition filed.

## 3. Web Searches (`websearch` MCP)

1. `mcp_websearch_web_search(query=""Buenrostro-Mendez" OR "Barbosa da Cunha" OR "Lopez-Campos" OR "Avila v. Bondi" Supreme Court certiorari 1225 1226", max_results=8)`
   - Result: Returned `supremecourt.gov` cert reply PDF in *Rhoney v. Barbosa da Cunha* (No. 26-104) discussing vehicle comparison across *Barbosa da Cunha*, *Lopez-Campos* (No. 25-1415), and *Buenrostro-Mendez* (No. 26-43), plus docket-history snippets confirming the Oct. 1, 2026 cert grant in No. 26-104.
2. `mcp_websearch_web_search(query=""Guadian" "Lopez Garcia" Supreme Court certiorari OR justice.gov", max_results=8)`
   - Result: Returned unrelated historical cases; confirmed OSG had not yet indexed a public brief page for newly docketed No. 26-742 on `justice.gov`.
3. `mcp_websearch_web_search(query=""Rhoney v. Barbosa da Cunha" "26-104" -site:forecast.agenticlearning.ai", max_results=8)`
   - Result: Returned Oyez, Wikipedia, FindLaw, and `supremecourt.gov` docket page for No. 26-104 confirming the Oct. 1, 2026 grant and ongoing Nov.–Dec. 2026 merits briefing.
4. `mcp_websearch_web_search(query="site:justice.gov "Barbosa da Cunha" OR "Lopez Garcia" "1225(b)(2)(A)"", max_results=8)`
   - Result: Returned OSG petition PDFs for *Rhoney v. Barbosa da Cunha* (Question Presented on 8 U.S.C. § 1225(b)(2)(A)), *Quinones v. Rodriguez Vazquez* (`2026-10/rodriguez_vazquez_final.pdf`), and *Padula v. Cirrus Rojas* (`2026-11/cirrus_rojas_final.pdf`).
5. `mcp_websearch_web_search(query=""Rhoney v. Barbosa da Cunha" "hold" site:justice.gov OR site:supremecourt.gov", max_results=8)`
   - Result: Returned OSG hold-petition text in *Rhoney* and respondent waiver PDF in *Quinones v. Rodriguez Vazquez* (No. 26-568) referencing pending *Rhoney v. Barbosa da Cunha* (No. 26-104).
6. `mcp_websearch_web_search(query=""Padula v. Cirrus Rojas" OR "Quinones v. Rodriguez Vazquez" OR "Guerrero Orellana" OR "Buele Morocho" OR "Santillan Quiroz" OR "Hernandez Alvarez" site:supremecourt.gov OR site:justice.gov", max_results=8)`
   - Result: Returned `supremecourt.gov` dockets and OSG pages for *Padula v. Cirrus Rojas* (No. 26-572) and *Quinones v. Rodriguez Vazquez* (No. 26-568), both showing Rule 34.6 paper-only entries, respondent waivers, conference distributions, and subsequent `"Response Requested"` orders.
7. `mcp_websearch_web_search(query=""hold the petition" "26-104" site:justice.gov", max_results=6)`
   - Result: Returned general OSG brief index entries mentioning No. 26-104.
8. `mcp_websearch_web_search(query=""Guerrero Orellana" OR "Buele Morocho" OR "Santillan Quiroz" OR "Hernandez Alvarez" "Petition for Writ of Certiorari" site:justice.gov", max_results=6)`
   - Result: Returned unrelated older OSG briefs; no indexed OSG pages yet for those captions.
9. `mcp_websearch_web_search(query="site:supremecourt.gov/docket "Guerrero Orellana" OR "Buele Morocho" OR "Santillan Quiroz" OR "Hernandez Alvarez" OR "Lopez Garcia"", max_results=8)`
   - Result: Returned unrelated dockets matching partial names plus historical held-petition docket examples.
10. `mcp_websearch_web_search(query=""26-104" "Rhoney" "argument" OR "January" OR "February" site:supremecourt.gov OR site:scotusblog.com", max_results=6)`
    - Result: Returned merits and amicus brief PDFs filed in No. 26-104 through December 7, 2026 summarizing the statutory arguments on 8 U.S.C. § 1225(b)(2)(A) vs. § 1226(a).
