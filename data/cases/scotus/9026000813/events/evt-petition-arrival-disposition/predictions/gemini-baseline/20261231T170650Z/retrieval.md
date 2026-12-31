# Retrieval Log

All external lookups executed beyond the provisioned record (`record/context.json`, `record/snapshots/2027-01-01.json`, `record/documents/*`, and `metrics/statpack.md`), including failed, empty, or rate-limited calls:

## 1. `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000813" --event "evt-petition-arrival-disposition" --role predictor` and `uv run fedcourts query --help`
   - No corpus reads; confirmed workspace paths and CLI filter flags.
2. `uv run fedcourts query --court scotus --citation "597 U.S. 1" --citation "602 U.S. 680" --limit 20`
   - `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned 0 rows, with CLI note explaining `citations` stores a case's own parallel reporter citations rather than a citing-cases graph.
3. `uv run fedcourts query --court scotus --docket-number 25-269`
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned `Selim Zherka v. Pamela Bondi, Attorney General` (`scotus/73275208`), `distribution_count: 3`, `disposition: "denied"` on `2026-01-20`.
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --include-open --limit 30`
   - Ran chained after `25-269` (~46 ranged GETs); returned most recent 30 granted SCOTUS petitions in the 2020s (followed by the `--limit 55` query below to capture the full 2026 grant year).
5. `uv run fedcourts query --court scotus --docket-number 24-1155 && uv run fedcourts query --court scotus --docket-number 26-204 && uv run fedcourts query --court scotus --docket-number 26-401 && uv run fedcourts query --court scotus --docket-number 26-708`
   - `24-1155` (`ranged corpus reads: 18 GET(s), 4718592 byte(s)`): returned `Melynda Vincent v. Pamela Bondi, Attorney General` (`scotus/72483637`), `distribution_count: 8`, `disposition: "denied"` on `2026-03-02`; chained lookups returned `26-204` (*Department of Justice v. Scott McNutt*, granted `2026-10-19`), `26-401`, and `26-708`.
6. `uv run fedcourts query --court scotus --disposition granted --era 2020s --include-open --limit 55` (filtered locally to `date_cert_granted >= '2026-01-01'`)
   - `ranged corpus reads: 46 GET(s), 11862016 byte(s)`
   - Returned all 2026 SCOTUS cert grants in the corpus, confirming no 18 U.S.C. § 922(g)(1) case is currently granted on the OT2026 merits docket.
7. `uv run fedcourts query --court scotus --originating-court cadc --era 2020s --limit 25`
   - Failed with CLI usage error (`No such option: --originating-court`); 0 corpus reads.
8. `uv run fedcourts query --court scotus --docket-number 25-1219 && uv run fedcourts query --court scotus --docket-number 25-1001`
   - `25-1219` (`ranged corpus reads: 20 GET(s), 5242880 byte(s)`): returned `United States v. Charles Hembree` (`scotus/73248556`, Solicitor General petitioner from CA5), `distribution_count: 1`, `disposition: "denied"` on `2026-10-05`.
   - `25-1001` (`ranged corpus reads: 0 GET(s), 0 byte(s)`): returned `Briani L. Doucet v. United States`.
9. `uv run fedcourts query --court scotus --docket-number 26-802`
   - `ranged corpus reads: 1 GET(s), 65536 byte(s)`
   - Returned `Rasheem Damonte Bogan, aka Sheem v. United States` (`scotus/9026000802`), filed `2026-12-29` by Lisa S. Blatt from CA8, open (`distribution_count: 0`).

## 2. CourtListener MCP Lookups

1. `search(type="o", court="scotus", q='"922(g)(1)"', filed_after="2024-06-21", num_results=20, fields=["caseName", "docketNumber", "dateFiled", "citation", "status"])`
   - Returned 8 opinion clusters (`query_id: 92925c12`): `United States v. Hemani` (No. 24-1234, 608 U.S. 772, `2026-06-18`), `United States v. Rahimi` (602 U.S. 680), `Erlinger v. United States` (602 U.S. 821), and `Hewitt v. United States` (606 U.S. 419).
2. `search(type="d", court="scotus", q='"922(g)(1)"', filed_after="2025-01-01", num_results=25, fields=["caseName", "docketNumber", "dateFiled"])`
   - Returned `count: 983` SCOTUS dockets (`query_id: 5b84129b`), showing high filing volume of § 922(g)(1) petitions (including `25-269` *Zherka* and `26-802` *Bogan*).
3. `search(type="o", court="scotus", case_name="Hemani", q='"922(g)(1)"', num_results=5, fields=["caseName", "docketNumber", "dateFiled", "opinion_id", "cluster_id", "snippet"])`
   - Returned 1 cluster (`query_id: 1495f019`): `United States v. Hemani`, `cluster_id: 11454471`.
4. `search(type="r", court="scotus", q='"922(g)(1)" AND ("Petition GRANTED" OR "certiorari granted")', filed_after="2025-01-01", num_results=20, fields=["caseName", "docketNumber", "dateFiled"])`
   - Returned 18 RECAP rows (`query_id: 129cbd64`), matching extension/text entries (including `24-1155` *Melynda Vincent v. Pamela Bondi*).
5. `search(type="o", court="cadc", case_name="Richardson", q='"922(g)(1)"', filed_after="2026-01-01", num_results=5, fields=["caseName", "docketNumber", "dateFiled", "citation", "cluster_id"])`
   - Returned 1 cluster (`query_id: 8101d80b`): `United States v. Garrick Richardson`, No. 24-3151 (`cluster_id: 10954582`, filed `2026-08-21`).
6. `get_endpoint_item(endpoint_id="clusters", item_id=11454471, fields=["case_name", "date_filed", "syllabus", "sub_opinions"])`
   - Returned `United States v. Hemani` cluster metadata (`opinion_id: 12141054`, empty syllabus).
7. `search(type="d", court="scotus", party_name="Hembree", filed_after="2026-01-01", num_results=10, fields=["caseName", "docketNumber", "dateFiled"])`
   - Returned 0 results (`query_id: 37cf8389`).
8. `search(type="o", court="ca5", docket_number="24-10760", num_results=5, fields=["caseName", "docketNumber", "dateFiled", "syllabus"])`
   - Returned 1 cluster (`query_id: b057d857`): `McNutt v. US Dept of Justice` (`2026-04-10`).
9. `read_document(opinion_id=12141054, chunk_index=0, chunk_size=4000)`
   - Returned `"No text is available for this document."`
10. `search(type="o", court="ca5", case_name="McNutt", q='"922"', num_results=3, fields=["caseName", "docketNumber", "dateFiled", "cluster_id"])`
    - Returned 0 results (`query_id: a182b2b9`).
11. `get_endpoint_item(endpoint_id="clusters", item_id=10954582, fields=["case_name", "date_filed", "sub_opinions"])`
    - Returned `United States v. Garrick Richardson` (`opinion_id: 11422182`).
12. `read_document(opinion_id=11422182, chunk_index=0, chunk_size=4500)` (first attempt)
    - Failed with HTTP 429 rate-limit throttle (`25/min`).
13. `search(type="o", court="ca5", docket_number="24-10760", num_results=3, fields=["caseName", "docketNumber", "dateFiled", "cluster_id"])`
    - Failed with HTTP 429 rate-limit throttle (`25/min`).
14. `search(type="o", court="ca9", docket_number="25-6214", num_results=3, fields=["caseName", "docketNumber", "dateFiled", "cluster_id"])`
    - Returned 0 results (`query_id: 4461dc4b`).
15. `search(type="o", court="ca11", docket_number="25-12042", num_results=3, fields=["caseName", "docketNumber", "dateFiled", "cluster_id"])`
    - Returned 0 results (`query_id: 9f514bc1`).
16. `search(type="o", court="ca3", docket_number="24-1998", num_results=3, fields=["caseName", "docketNumber", "dateFiled", "cluster_id"])`
    - Returned 1 result (`query_id: 2ff74d2d`): `United States v. James Abrams` (`cluster_id: 10781892`).
17. `read_document(opinion_id=11422182, chunk_index=0, chunk_size=4500)` (retry)
    - Succeeded; read opening chunk of *United States v. Garrick Richardson* (D.C. Cir. Aug. 21, 2026).
18. `read_document(opinion_id=11422182, chunk_index=[1, 2], chunk_size=4500)`
    - Succeeded; read chunks 1–2 of *Richardson* reviewing *Heller*, *Medina*, *Bruen*, and *Rahimi*.
19. `read_document(opinion_id=11422182, chunk_index=3, chunk_size=4500)`
    - Succeeded; read chunk 3 of *Richardson*, confirming D.C. Circuit reaffirmed *Medina* while preserving its reservation for "minor or regulatory" predicate offenses.
20. `search(type="d", court="scotus", party_name="Richardson", filed_after="2026-08-01", num_results=10, fields=["caseName", "docketNumber", "dateFiled"])`
    - Returned 10 dockets (`query_id: eafd3972`), none for *Garrick Richardson*.
21. `search(type="d", court="scotus", party_name="Ginevan", filed_after="2026-11-01", num_results=10, fields=["caseName", "docketNumber", "dateFiled"])`
    - Returned 0 results (`query_id: 6256ebad`).

## 3. Open-Web (`websearch` MCP) Lookups

1. `web_search(query='"922(g)(1)" Supreme Court certiorari granted 2026', max_results=5)`
   - Returned `supremecourt.gov` petition/reply PDFs (`25-1001` *Doucet* confirming *United States v. Hemani*, No. 24-1234, concerned 18 U.S.C. § 922(g)(3); `26-5235` *Taylor* October 16, 2026 reply noting the § 922(g)(1) circuit split remained ungranted).
2. `web_search(query='"Department of Justice" "McNutt" "26-204" Supreme Court', max_results=5)`
   - Returned `supremecourt.gov` amicus brief PDFs in *DOJ v. McNutt*, No. 26-204 (Fifth Circuit firearm case distinct from § 922(g)(1)).
3. `web_search(query='"United States v. Hembree" "922(g)(1)" certiorari OR Supreme Court', max_results=5)`
   - Returned the Solicitor General's cert petition PDF in *United States v. Hembree*, No. 25-1219, and SCOTUSblog's factual docket summary recording that certiorari was denied on October 5, 2026.
