# Retrieval Log — `scotus/9026000517` (`evt-petition-disposition`)

Mode: `forward` (`decided_before: null`). No published or external forecasts of No. 26-517 were sought or encountered.

## 1. Corpus CLI Lookups (`fedcourts query`)

1. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`
   - Stderr: `ranged corpus reads: 6 GET(s), 1441792 byte(s)`
   - Returned: 5 recent OT2026 resolved `denied` SCOTUS rows (`26A785`, `26-6246`, etc.) showing `sal-v10` fields, counsel structure, and distribution counts.
2. `uv run fedcourts query --court ca5 --era 2020s --limit 5`
   - Stderr: `ranged corpus reads: 6 GET(s), 1376256 byte(s)` (printed after the `===CA5===` separator in the combined shell invocation)
   - Returned: 5 Fifth Circuit 2020s corpus priors.
3. `uv run fedcourts query --court scotus --citation "145 S. Ct. 124" --include-applications`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned: 0 rows (CLI note that only 195 SCOTUS rows in scope carry parallel reporter citations; Petitioner's prior motion `24M3`, `145 S. Ct. 124`, was already identified via CourtListener below).
4. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 3`
   - Stderr: `ranged corpus reads: 24 GET(s), 6291456 byte(s)`
   - Returned: 3 recent OT2026 `gvr` dispositions (`25-1421` *Casarez v. Irigoyen Farms*, `26-5528` *Huffman v. United States*, `25-442` *Roybal v. Griffith*) to compare GVR distribution counts, SG participation, and posture.
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5`
   - Stderr: `ranged corpus reads: 2 GET(s), 524288 byte(s)`
   - Returned: 5 recent OT2026 `granted` rows (`25-1236` *Abrams v. United States*, `25-944` *Robinhood Markets v. Sodha*, `26-239` *Mullin v. RAICES*, `26A560` *Mullin v. Friends of the Ruidosa Church*, `25-1408` *Goldman Sachs v. Brown*) showing typical 2–4 conference distributions, Supreme Court specialist counsel, and amicus participation.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", case_name="Perez v. Disney", num_results=10, fields=[...])`
   - Returned 1 published cluster: *Alejandro Evaristo Perez v. Disney Corporation*, No. `24M3`, `145 S. Ct. 124` (`cluster_id: 11156239`, `dateFiled: 2024-10-07`, `court_id: scotus`).
2. `mcp_courtlistener_search(type="r", case_name="Perez v. Disney", num_results=10, fields=[...])`
   - Returned 5 RECAP dockets, including the originating district court action *Perez v. Disney Corporation*, S.D. Tex. No. `4:21-cv-00765` (`docket_id: 59715616`, filed `2021-03-09`, terminated `2024-08-01`, `suitNature: Copyright`) and C.D. Cal. No. `2:21-cv-03490` (`docket_id: 59855278`).
3. `mcp_courtlistener_search(type="o", case_name="Perez v. Walt Disney", num_results=10, fields=[...])`
   - Returned 0 published opinions (default `stat_Published` filter).
4. `mcp_courtlistener_search(type="o", citation="391 F.3d 1000", num_results=5, fields=[...])`
   - Verified Petitioner's primary cited authority: *Michael J. Rossi, Dba Internet movies.com v. Motion Picture Association of America Inc.*, `391 F.3d 1000` (9th Cir. Dec. 1, 2004) (`cluster_id: 788608`), holding under 17 U.S.C. § 512(f) that DMCA takedown notices require only subjective good faith.
5. `mcp_courtlistener_search(type="o", docket_number="23-20432", num_results=5, fields=[...])`
   - Returned 0 results without `stat_Unpublished=true`.
6. `mcp_courtlistener_search(type="o", docket_number="22-20084", num_results=5, fields=[...])`
   - Returned 0 results without `stat_Unpublished=true`.
7. `mcp_courtlistener_search(type="o", court="scotus", case_name="Alejandro Evaristo Perez", num_results=10, fields=[...])`
   - Returned 1 cluster (`24M3`, `145 S. Ct. 124`, `opinion_id: 11705475`).
8. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=25, query={"docket": 59715616, "order_by": "-entry_number", "fields": ["entry_number", "date_filed", "description"]})`
   - Returned 25 docket entries from S.D. Tex. No. `4:21-cv-00765` (most unnumbered/empty descriptions on that ordering).
9. `mcp_courtlistener_read_document(opinion_id=11705475)`
   - Returned `{"error": "No text is available for this document."}` (stub order entry for `145 S. Ct. 124`).
10. `mcp_courtlistener_search(type="o", court="ca5", q=""Alejandro Evaristo Perez"", num_results=10, fields=[...])`
    - Returned 0 results without `stat_Unpublished=true`.
11. `mcp_courtlistener_search(type="rd", court="txsd", docket_number="4:21-cv-00765", order_by="entry_date_filed desc", num_results=25, fields=[...])`
    - Returned the latest 25 RECAP document entries in S.D. Tex. No. `4:21-cv-00765` (through Entry 129 on `2024-10-29`), confirming `ECF 115` (`2023-12-12`, Supreme Court denial notice), `ECF 116`–`117` (`2024-05-17`, Fifth Circuit order/mandate), `ECF 118` (`2024-08-01`, `Judgment - Final`), `ECF 120` (`2024-08-12`, `Notice of Appeal`), and `ECF 128`–`129` (`2024-10-09` and `2024-10-29`, Fifth Circuit dismissal order and mandate).
12. `mcp_courtlistener_search(type="o", court="ca5", case_name="Perez v. Disney", stat_Published=true, stat_Unpublished=true, num_results=10, fields=[...])`
    - Returned both prior unpublished Fifth Circuit opinions in the same district court case: No. `23-20432` (`cluster_id: 9497037`, `opinion_id: 9963650`, filed `2024-04-25`) and No. `22-20084` (`cluster_id: 9394531`, `opinion_id: 9390007`, filed `2023-04-26`).
13. `mcp_courtlistener_search(type="rd", court="txsd", docket_number="4:21-cv-00765", available_only=true, order_by="entry_date_filed desc", num_results=20, fields=[...])`
    - Returned 7 available district-court filings (`ECF 1` Complaint, `ECF 11` Affidavit, `ECF 42` M&R, `ECF 50` Recusal of Judge Eskridge and reassignment to Judge Ellison, `ECF 54` Order adopting M&R, `ECF 92`–`93` motions).
14. `mcp_courtlistener_read_document(opinion_id=9390007)`
    - Read full text (6,251 chars) of *Perez v. The Walt Disney Company*, No. `22-20084` (5th Cir. Apr. 26, 2023) (unpublished per curiam): affirmed Rule 12(b)(2) personal-jurisdiction dismissal over TWDC in S.D. Tex. No. `4:21-cv-00765`, reversed only to make the jurisdictional dismissal without prejudice rather than with prejudice, and remanded.
15. `mcp_courtlistener_read_document(opinion_id=9963650)`
    - Read full text (7,149 chars) of *Perez v. Disney Corp., et al.*, No. `23-20432` (5th Cir. Apr. 25, 2024) (unpublished per curiam): affirmed Judge Ellison's dismissal of the fourth amended complaint (without prejudice under Rule 12(b)(2) as to non-resident Disney entities and with prejudice under Rule 12(b)(6) as to Disney ABC Inc. on 17 U.S.C. § 106A, IIED, and 15 U.S.C. § 1 claims).

## 3. Web Searches

None attempted.
