# Retrieval Log (`retrieval.md`)

Mode in `record/context.json`: `forward` (cutoff `2026-12-03`). Below is every lookup attempted beyond the provisioned files in `data/cases/scotus/73275179/record/` and the repository's stable prompt/schema/statpack inputs:

## 1. Local Corpus CLI (`uv run fedcourts ...`)

1. `uv run fedcourts paths --court "scotus" --docket "73275179" --event "evt-argument-judgment" --role predictor && uv run fedcourts query --help`
   - Result: Resolved `case_id` (`scotus/73275179`), `corpus` (`corpus/corpus.db`), and `event` path; printed `fedcourts query` CLI flags. No corpus reads.
2. `uv run fedcourts query --stage merits --court scotus --topic "Second Amendment firearms Bruen Heller common use" --limit 15 && uv run fedcourts query --stage merits --court scotus --topic "suggestion of mootness consolidated Munsingwear vacatur Acheson" --limit 10`
   - Result: Failed (Exit Code 2: `No such option: --stage`). No corpus reads.
3. `uv run fedcourts query --court scotus --docket-number 25-566 --include-open --full && uv run fedcourts query --court scotus --citation "601 U.S. 1" --limit 5 && uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`
   - Result:
     - First query (`--docket-number 25-566 --include-open --full`): `ranged corpus reads: 21 GET(s), 5505024 byte(s)` — returned open consolidated companion row `scotus/73279009` (*Eddie Grant, Jr., et al. v. Ronnell Higgins, et al.*).
     - Second query (`--citation "601 U.S. 1"`): `ranged corpus reads: 0 GET(s), 0 byte(s)` — returned 0 rows with note that only 195 SCOTUS rows carry reporter parallel citations.
     - Third query (`--disposition granted --era 2020s --limit 10`): returned 10 resolved 2020s granted SCOTUS rows.
4. `uv run fedcourts query --court scotus --lower-court ca7 --disposition granted --era 2020s --limit 15`
   - Result: Failed (Exit Code 2: `No such option: --lower-court`). No corpus reads.
5. `uv run fedcourts query --court scotus --citation "601 U.S. 1" --full`
   - Result: `ranged corpus reads: 0 GET(s), 0 byte(s)` — empty result with parallel-citation coverage note.
6. `uv run fedcourts query --court scotus --docket-number 22-429 --full && uv run fedcourts query --court scotus --docket-number 18-280 --full`
   - Result:
     - First query (`--docket-number 22-429`): `ranged corpus reads: 17 GET(s), 4456448 byte(s)` — returned *Acheson Hotels, LLC v. Deborah Laufer* (`scotus/67855146`), confirming `merits_judgment: "vacated"` on a post-argument *Munsingwear* vacatur.
     - Second query (`--docket-number 18-280`): returned *New York State Rifle & Pistol Ass'n v. City of New York* (`scotus/63118873`), confirming `merits_judgment: "vacated"`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="Wolford v. Lopez", num_results=5)`
   - Result: Returned 3 results, including *Wolford v. Lopez*, No. 24-1046, decided June 25, 2026 (`opinion_id: 11347760`, author Samuel Alito).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Acheson Hotels", num_results=5)`
   - Result: Returned 2 results, including *Acheson Hotels, LLC v. Laufer*, 601 U.S. 1 (2023) (`opinion_id: 9931117`, author Amy Coney Barrett).
3. `mcp_courtlistener_get_endpoint_item(endpoint_id="dockets", item_id=73275179)`
   - Result: Returned SCOTUS docket metadata (`Christopher Khaya v. Cook County, Illinois`, `25-238`, `date_filed: "2025-08-29"`, `date_terminated: null`).
4. `mcp_courtlistener_read_document(opinion_id=9931117, chunk_index=0, chunk_size=12000)`
   - Result: Read opening chunk of *Acheson Hotels, LLC v. Laufer*, 601 U.S. 1 (2023).
5. `mcp_courtlistener_read_document(opinion_id=11347760, chunk_index=0, chunk_size=12000)`
   - Result: Read opening syllabus chunk of *Wolford v. Lopez* (2026).
6. `mcp_courtlistener_search(type="r", case_name="Viramontes v. County of Cook", num_results=10)`
   - Result: Returned 2 lower-court dockets: Seventh Circuit No. `24-1437` (`docket_id: 68369237`) and N.D. Ill. No. `1:21-cv-04595` (`docket_id: 60319877`).
7. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", query={"docket": 73275179, ...})`
   - Result: Returned 0 docket entries (`results: []`).
8. `mcp_courtlistener_read_document(opinion_id=11347760, chunk_index=1, chunk_size=4000)`
   - Result: Read *Wolford v. Lopez* syllabus chunk 1 (*Bruen* step-one/step-two summary).
9. `mcp_courtlistener_search(type="o", court="scotus", case_name="Hemani", num_results=5)`
   - Result: Returned *United States v. Hemani*, No. 24-1234, decided June 18, 2026 (`opinion_id: 11344434`, author Neil Gorsuch).
10. `mcp_courtlistener_search(type="rd", docket_number="1:21-cv-04595", order_by="entry_date_filed desc", num_results=20)`
    - Result: Returned most recent N.D. Ill. filings through June 24, 2025 mandate/judgment.
11. `mcp_courtlistener_read_document(opinion_id=11347760, chunk_index=2, chunk_size=4000)`
    - Result: Read *Wolford v. Lopez* syllabus chunk 2.
12. `mcp_courtlistener_read_document(opinion_id=11344434, chunk_index=0, chunk_size=8000)`
    - Result: Returned error (`No text is available for this document.`).
13. `mcp_courtlistener_read_document(opinion_id=11347760, chunk_index=3, chunk_size=4000)`
    - Result: Read *Wolford v. Lopez* syllabus vote lineup (6–3 reversed and remanded: Alito for Roberts, Thomas, Gorsuch, Kavanaugh, Barrett; Barrett concurring joined in part by Thomas and Gorsuch; Kagan dissenting; Jackson dissenting joined by Sotomayor).
14. `mcp_courtlistener_search(type="rd", docket_number="1:21-cv-04595", document_number=1, num_results=5)`
    - Result: Located N.D. Ill. Complaint (`recap_document_id: 178937746`).
15. `mcp_courtlistener_search(type="rd", docket_number="1:21-cv-04595", document_number=128, num_results=5)`
    - Result: Located Plaintiffs' Response to Order to Show Cause on standing/mootness (`recap_document_id: 387210931`).
16. `mcp_courtlistener_read_document(recap_document_id=387210931)`
    - Result: Read Plaintiffs' Feb 26, 2024 Response on standing/nominal damages under *Uzuegbunam* and Illinois's overlapping 2023 ban.
17. `mcp_courtlistener_read_document(recap_document_id=178937746, chunk_index=2, chunk_size=10000)`
    - Result: Read Complaint pages 10–19 (confirming individual/organizational allegations and prayer for nominal damages).
18. `mcp_courtlistener_search(type="rd", docket_number="1:21-cv-04595", document_number=127, num_results=5)`
    - Result: Located Defendants' Response on standing (`recap_document_id: 387043149`; text not read).
19. `mcp_courtlistener_read_document(opinion_id=9931117, chunk_index=1, chunk_size=10000)`
    - Result: Read *Acheson Hotels, LLC v. Laufer*, 601 U.S. at 4–5 (*Munsingwear* vacatur after post-grant suggestion of mootness).
20. `mcp_courtlistener_search_document(opinion_id=9931117, query="deferred", snippet_size=500)`
    - Result: Located `601 U.S. at 4` sentence on deferring a post-briefing suggestion of mootness until after oral argument.
21. `mcp_courtlistener_search(type="oa", court="scotus", docket_number="25-238", num_results=5)`
    - Result: Returned 0 results (`count: 0`).

## 3. Web Fetch and Web Search Calls

1. `web_fetch` on `https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/25-238.html`
   - Result: Empty response.
2. `web_fetch` on `https://www.supremecourt.gov/oral_arguments/argument_transcripts/2026/25-238_a86c.pdf`
   - Result: Empty response.
3. `google_web_search(query='site:supremecourt.gov "25-238" "mootness"')`
   - Result: Returned a grounded summary describing the Nov 5 Suggestion of Mootness (arguing Viramontes's withdrawal removed the AR-15 plaintiff), Nov 11 Response (citing Khaya's IMI Galil rifle and nominal damages), Nov 13 Reply, and Nov 24 deferral order, plus a grounded sentence citing secondary sites (`gunplace.com`, `scotusblog.com`, etc.) stating "Reports indicate the bench was skeptical of the County's eleventh-hour mootness push" alongside an inaccurate claim of oral-argument mootness questioning contradicted by the verbatim 158-page transcript. Stopped web searching immediately after the next in-flight call, set aside the secondary characterization, and disclosed in `flags.json` (`forecast-exposure`, `info`).
4. `google_web_search(query='site:supremecourt.gov "25-238_a86c.pdf" "REBUTTAL ARGUMENT OF PETER A. PATTERSON"')`
   - Result: Returned the opening three sentences of Mr. Patterson's rebuttal on transcript page 160 (restating *Heller* and *Bruen* on common use). No further web calls made.
