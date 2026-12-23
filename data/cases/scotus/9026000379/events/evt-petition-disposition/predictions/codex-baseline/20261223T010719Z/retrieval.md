# Retrieval record

## Local reference and corpus

`uv run fedcourts paths --court scotus --docket 9026000379 --event evt-petition-disposition --role predictor` resolved the event and corpus paths. `uv run fedcourts query --help` supplied filter syntax. I read the cert cuts and sal-v10 table in `metrics/statpack.md` and checked the prior-Term federal counts and OT2025 fee classes in `metrics/statpack.json`.

- `uv run fedcourts query --court scotus --merits-judgment any --case-name Noem --limit 4` returned no judged match in the covered period. `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 1` returned Interior v. Shoshone-Bannock Tribes and showed the available fields. `ranged corpus reads: 5 GET(s), 1310720 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 60` returned recent grants including applications. Scanned captions and distribution counts for immigration cases. `ranged corpus reads: 67 GET(s), 17563648 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-1223` returned Montoya Palacios, Fourth Circuit, granted June 29. No identity of issues assumed. `ranged corpus reads: 20 GET(s), 5242880 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-886` returned Genalo v. Black, granted June 15 after three distributions, merits terminated by voluntary dismissal. `ranged corpus reads: 0 GET(s), 0 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 26-104` returned Sukmanowski v. Barbosa da Cunha, granted October 1 after one distribution. `ranged corpus reads: 1 GET(s), 262144 byte(s)`

## Web search

The websearch MCP query `site:justice.gov "Genalo" "26-379" petition before judgment D.C. question presented` was cancelled because interactive approval was unavailable. No results.

## CourtListener MCP

1. `call_endpoint` docket-entries for 73412762 returned 22 entries, including the March 20 order reference, summary affirmance motion, letters and a notice with a different Supreme Court number.
2. `call_endpoint` recap-documents for 73412762 showed no available copies.
3. `get_endpoint_item` dockets 73412762 with originating_court_information failed field validation.
4. Retried `get_endpoint_item` dockets 73412762 with original_court_info. Confirmed C. v. Noem and May 20 filing, no originating number.
5. RECAP search in NYSD and NYED for "26-1396" with entry dates bounded by May 18 and June 2, 2026 returned zero.
6. Opinion search in NYSD and NYED for "Genalo" with March 19–21 date bounds returned zero.
7. RECAP search in NYSD and NYED by case name C. v. Noem with the same March entry bounds returned zero.
8. Second Circuit opinion search for "1225(b)(2)" after January 1, 2026 found the panel and rehearing records in Barbosa da Cunha.
9. NYSD RECAP search for attorney Coffrin and party Genalo returned six other cases.
10. `call_endpoint` dockets NYSD with case_name__icontains D.C. v. Noem failed parameter validation.
11. NYSD RECAP case name search for "D.C." "Noem" before March 21 returned zero.
12. Second Circuit opinion search for Black, docket 20-3224, returned panel and rehearing clusters.
13. RECAP search for "Genalo" AND "26-379" after September 20 in the Second Circuit and NYSD, NYWD, NYED, NYND, CTD and VTD returned zero.
14. `get_endpoint_item` clusters 9509323 supplied the Black citation and two opinion IDs.
15. `get_endpoint_item` clusters 10710403 supplied the Black rehearing opinion ID.
16. `read_document` 9975936, opening chunk, reported no text for that copy of Black.
17. `read_document` 11176990, opening chunk, confirmed the denial of rehearing and separate opinions.
18. `read_document` 11551050, opening chunk, identified the § 1225 versus § 1226(a) issue in Barbosa da Cunha.
19. `read_document` 11556290, opening chunk, supplied the Black panel’s statement of its due process holding and procedures.
20. Opinion search for "26-379" AND "Genalo" between September 20 and December 23 returned zero.
21. NYSD opinion search with March 18–23 date bounds returned D.C. v. Kristi Noem, 26 Civ. 1833, March 20.
22. NYSD RECAP search for party Arteta with March 19–21 entry bounds found C. v. Noem, 1:26-cv-01833, among eleven dockets.
23. `get_endpoint_item` clusters 11083361 identified opinion 11570555.
24. `call_endpoint` docket-entries for 72370811, ten latest entries, showed notice of appeal from the district opinion and transmission on May 19.
25. `read_document` 11570555 supplied the district opinion. Reviewed the facts, Black analysis and relief.
26. `call_endpoint` recap-documents for 72370811 document 27 identified an unavailable letter.
27. `get_endpoint_item` opinions 11551050 confirmed cluster 11075723 for the Barbosa da Cunha link.
