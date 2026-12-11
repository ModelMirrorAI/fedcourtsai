# Retrieval Log

Mode: `forward` (`decided_before: null`). No queries were run for this case's own Supreme Court docket, disposition, or third-party forecasts.

## 1. Corpus Lookups (`fedcourts query`)

1. Command:
   `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   Stderr transfer line:
   `ranged corpus reads: 44 GET(s), 11534336 byte(s)`
   Returned: 10 recent OT2026 resolved `granted` SCOTUS rows (cert petitions and interim applications) for salience-score, distribution-count, and amicus context.

2. Command:
   `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   Stderr transfer line:
   `ranged corpus reads: 0 GET(s), 0 byte(s)`
   Returned: 10 recent OT2026 resolved `denied` SCOTUS rows.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `case_name="O'Connor v. Eubanks"`, `num_results=5`, `fields=["caseName", "citation", "court", "dateFiled", "cluster_id", "opinions", "snippet"]`):
   Returned 4 results, including the August 26, 2026 Sixth Circuit opinion (`cluster_id: 10958598`, `opinion_id: 11426203`), the earlier 2023 Sixth Circuit opinion (`83 F.4th 1018`), and the 2024 Supreme Court cert denials (`145 S. Ct. 371`, `145 S. Ct. 372`).
2. `mcp_courtlistener_search` (`type="o"`, `case_name="Hignell-Stark v. City of New Orleans"`, `num_results=5`, `fields=["caseName", "citation", "court", "dateFiled", "cluster_id", "opinions", "snippet"]`):
   Returned 2 Fifth Circuit results: `154 F.4th 345` (Oct. 7, 2025, `opinion_id: 11574237`, authored by Judge Edith Jones) and `46 F.4th 317` (Aug. 22, 2022).
3. `mcp_courtlistener_search` (`type="o"`, `q=""short-term rental" "rational basis" "due process""`, `num_results=10`, `fields=["caseName", "citation", "court", "dateFiled", "cluster_id", "opinions", "snippet"]`):
   Returned 10 of 35 opinions addressing constitutional rational-basis/due-process challenges to short-term rental ordinances, including *Nekrilov v. City of Jersey City*, `45 F.4th 662` (3d Cir. 2022), *Hignell-Stark v. City of New Orleans*, `154 F.4th 345` (5th Cir. 2025), *Moskovic v. City of New Buffalo*, `638 F. Supp. 3d 770` (W.D. Mich. 2022), and the Fifth Circuit opinion below in *Marfil v. City of New Braunfels*, `178 F.4th 941` (5th Cir. 2026).
4. `mcp_courtlistener_read_document` (`opinion_id=11426203`, `chunk_index=0`, `chunk_size=8000`):
   Read chunk 0 of *O'Connor v. Eubanks* (6th Cir. Aug. 26, 2026, Thapar, J.), confirming the case concerned Michigan's retention of interest on unclaimed accounts held in state custody under Michigan's Uniform Unclaimed Property Act.
5. `mcp_courtlistener_search_document` (`opinion_id=11574237`, `query="property interest"`):
   Returned `"No text is available for this document."` for *Hignell-Stark* (`154 F.4th 345`).
6. `mcp_courtlistener_search_document` (`opinion_id=11616077`, `query="substantive due process"`):
   Returned `"No text is available for this document."` for *Nekrilov* (`45 F.4th 662`).
7. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Hignell-Stark"`, `num_results=5`, `fields=["caseName", "citation", "dateFiled", "docketNumber"]`):
   Returned 0 results.
8. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Nekrilov"`, `num_results=5`, `fields=["caseName", "citation", "dateFiled", "docketNumber"]`):
   Returned 0 results.
9. `mcp_courtlistener_read_document` (`opinion_id=11426203`, `chunk_index=[1, 2]`, `chunk_size=8000`):
   Read chunks 1–2 of *O'Connor v. Eubanks* (6th Cir. Aug. 26, 2026), verifying the exact passage citing *Roth* and *Tyler v. Hennepin County* and confirming Judge Thapar's holding rested on Michigan statutory text, nineteenth-century Michigan escheat common law, and the common-law rule that interest follows principal.
10. `mcp_courtlistener_search` (`type="o"`, `case_name="Danker v. City of Council Bluffs"`, `num_results=5`, `fields=["caseName", "citation", "court", "dateFiled", "cluster_id"]`):
    Returned 2 results (`53 F.4th 420` (8th Cir. 2022) and `569 F. Supp. 3d 866` (S.D. Iowa 2021)).
11. `mcp_courtlistener_search` (`type="o"`, `case_name="Tiwari v. Friedlander"`, `num_results=5`, `fields=["caseName", "citation", "court", "dateFiled", "cluster_id"]`):
    Returned 2 results: `26 F.4th 355` (6th Cir. 2022) and the Supreme Court's denial of certiorari at `143 S. Ct. 444` (Nov. 21, 2022).
12. `mcp_courtlistener_search` (`type="o"`, `case_name="Nekrilov v. City of Jersey City"`, `num_results=5`, `fields=["caseName", "citation", "court", "dateFiled", "cluster_id"]`):
    Returned 2 results (`45 F.4th 662` (3d Cir. 2022) and `528 F. Supp. 3d 252` (D.N.J. 2021)).
13. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Sensational Smiles"`, `num_results=5`, `fields=["caseName", "citation", "dateFiled", "docketNumber"]`):
    Failed with HTTP 429 rate-limit throttle (`25/min`). (Citation `cert. denied, 577 U.S. 1137 (2016)` was already verified directly in `petition.txt` at Pet. 18.)
14. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="St. Joseph Abbey"`, `num_results=5`, `fields=["caseName", "citation", "dateFiled", "docketNumber"]`):
    Failed with HTTP 429 rate-limit throttle (`25/min`). (Citation `cert. denied, 571 U.S. 952 (2013)` was already verified directly in `petition.txt` at Pet. 22.)
15. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Danker"`, `num_results=5`, `fields=["caseName", "citation", "dateFiled", "docketNumber"]`):
    Failed with HTTP 429 rate-limit throttle (`25/min`).

## 3. Open-Web Searches

None attempted.
