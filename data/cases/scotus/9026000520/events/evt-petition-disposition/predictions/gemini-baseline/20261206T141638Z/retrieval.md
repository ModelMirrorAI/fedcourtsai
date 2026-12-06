# Retrieval Log

All external lookups attempted beyond the provisioned files in `data/cases/scotus/9026000520/`:

## 1. Corpus CLI Lookups (`fedcourts query`)

1. `uv run fedcourts query --court scotus --era 2020s --limit 10`
   - Transfer stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 10 recent 2020s SCOTUS resolved rows (mostly December 2026 denials and capital stay/cert matters) confirming corpus schema and recent live-slice resolution patterns.
2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer stderr: `ranged corpus reads: 41 GET(s), 10682368 byte(s)`
   - Result: Returned 10 recent OT2026/2020s granted SCOTUS cert petitions (illustrating typical multi-distribution / amicus / federal-circuit profiles of granted petitions).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `court="ca2"`, `case_name="Francis v. Kings Park Manor"`, `num_results=5`)
   - Result: Returned 7 Second Circuit opinion clusters, including the en banc decision *Francis v. Kings Park Manor, Inc.*, 992 F.3d 67 (2d Cir. Mar. 25, 2021) (`cluster_id=4867798`, `opinion_id=4671577`).
2. `mcp_courtlistener_search` (`type="o"`, `court="ca7"`, `case_name="Wetzel v. Glen St. Andrew"`, `num_results=5`)
   - Result: Returned 3 Seventh Circuit entries for *Wetzel v. Glen St. Andrew Living Community, LLC*, 901 F.3d 856 (7th Cir. Aug. 27, 2018) (`cluster_id=8443663`, `opinion_id=8415085`).
3. `mcp_courtlistener_read_document` (`opinion_id=4671577`, `chunk_index=[0, 1]`, `chunk_size=8000`)
   - Result: Read the opening 16,000 characters of the Second Circuit's 7-5 en banc opinion in *Francis v. Kings Park Manor, Inc.*, 992 F.3d 67 (2d Cir. 2021).
4. `mcp_courtlistener_search_document` (`opinion_id=4671577`, `query="Wetzel"`)
   - Result: Returned 20 of 37 matches discussing how the en banc Second Circuit distinguished/addressed *Wetzel v. Glen St. Andrew Living Community, LLC*, 901 F.3d 856 (7th Cir. 2018).
5. `mcp_courtlistener_search` (`type="o"`, `court=["ca1", "ca3", "ca4", "ca5", "ca6", "ca7", "ca8", "ca9", "ca10", "ca11", "cadc", "scotus"]`, `q='"992 F.3d 67" OR "Kings Park Manor"'`, `num_results=20`)
   - Result: Returned 0 results (multi-court list filter with quoted OR query matched nothing).
6. `mcp_courtlistener_search` (`type="o"`, `q='"Kings Park Manor" "992 F.3d"'`, `num_results=20`)
   - Result: Returned 30 citing opinions across federal appellate, district, and state courts (including *Morris v. West Hayden Estates First Addition*, 104 F.4th 1128 (9th Cir. 2024), *Leroy v. Delta Air Lines, Inc.*, 36 F.4th 469 (2d Cir. 2022), and *Peoples v. CIH Properties* (`cluster_id=10953955`)).
7. `mcp_courtlistener_search` (`type="o"`, `case_name="Edstrom v. St. Nicks Alliance"`, `num_results=10`)
   - Result: Returned 3 state appellate entries for the underlying litigation: *Edstrom v. St. Nicks Alliance Corp.*, 2021 NY Slip Op 03112 (N.Y. App. Div. 1st Dep't May 13, 2021) (`cluster_id=4884093`, `4882782`) and *James Edstrom v. St. Nicks Alliance Corp.*, 44 N.Y.3d 908, 273 N.E.3d 244 (N.Y. Dec. 16, 2025) (`cluster_id=11080667`).
8. `mcp_courtlistener_search` (`type="o"`, `q='"583 F.3d 690" OR "Honce v. Vigil"'`, `num_results=10`)
   - Result: Returned 141 results confirming *Committee Concerning Community Improvement v. City of Modesto*, 583 F.3d 690 (9th Cir. 2009), and citing cases (*Fox v. Gaines*, 4 F.4th 1293 (11th Cir. 2021); *Wetzel*, 901 F.3d 856).
9. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=4884093`, `fields=["case_name", "date_filed", "citations", "sub_opinions"]`)
   - Result: Returned cluster metadata and `opinion_id=4687872` for *Edstrom v. St. Nicks Alliance Corp.*, 2021 NY Slip Op 03112 (May 13, 2021).
10. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=9567477`, `fields=["case_name", "date_filed", "citations", "sub_opinions"]`)
    - Result: Confirmed *Jeremy Morris v. West Hayden Estates First Add.*, 104 F.4th 1128 (9th Cir. June 17, 2024) and its sub-opinion IDs.
11. `mcp_courtlistener_search` (`type="o"`, `citation="1 F.3d 1085"`, `num_results=3`)
    - Result: Verified *Honce v. Vigil*, 1 F.3d 1085 (10th Cir. Aug. 25, 1993) (`cluster_id=627490`), correcting the OCR/petition mis-citation `"House v. Vigil, 1 F.3d 1085, 1088-90 (10th Cir.. 1998)"`.
12. `mcp_courtlistener_search_document` (`opinion_id=10042600`, `query="Kings Park Manor"`)
    - Result: 0 matches in short state order (`total_chars=3130`).
13. `mcp_courtlistener_search_document` (`opinion_id=10034090`, `query="Kings Park Manor"`)
    - Result: Returned error `"No text is available for this document."`
14. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10953955`, `fields=["case_name", "date_filed", "citations", "sub_opinions"]`)
    - Result: Returned metadata and `opinion_id=11421554` for *Peoples v. CIH Properties* (decided Aug. 20, 2026).
15. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q='"Kings Park Manor" OR "Glen St. Andrew"'`, `num_results=10`)
    - Result: Returned 1 SCOTUS order, *Glen St. Andrew Living Community, LLC v. Wetzel*, 139 S. Ct. 1249, 203 L. Ed. 2d 269 (Feb. 22, 2019) (denying certiorari).
16. `mcp_courtlistener_read_document` (`opinion_id=4687872`)
    - Result: Read the full published slip text (`7139` chars) of *Edstrom v. St. Nicks Alliance Corp.*, 2021 NY Slip Op 03112 (N.Y. App. Div. 1st Dep't May 13, 2021), verifying the exact text of Appendix 2 against the OCR-derived petition.
17. `mcp_courtlistener_search_document` (`opinion_id=[11667818, 11421554]`, `query="Kings Park Manor"`)
    - Result: `11667818` returned `"No text is available for this document."`; `11421554` (*Peoples v. CIH Properties*) returned 3 snippets citing *Francis v. Kings Park Manor, Inc.*, 992 F.3d 67, 73 (2d Cir. 2021) on pleading discriminatory intent.

## 3. Web Searches
- None attempted.
