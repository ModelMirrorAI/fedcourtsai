# Retrieval Log (`scotus/9026000782` — `evt-petition-arrival-disposition`)

All lookups beyond the provisioned files under `data/cases/scotus/9026000782/` and the committed repo `metrics/` files are recorded below. No queries were made for this case's own disposition, docket number (`26-782`), or forecasts, and no web searches were attempted.

## 1. Corpus CLI (`fedcourts query`)

1. `uv run fedcourts query --help`
   - Transfer line: *(none — help text)*
   - Result: Returned CLI flag documentation for structured corpus retrieval.

2. `uv run fedcourts query --court scotus --docket-number 25-840`
   - Transfer line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned 1 row (`scotus/73280341`, *International Partners for Ethical Care, Inc., et al. v. Bob Ferguson, Governor of Washington, et al.*, docket `25-840`, OT2026 granted merits case cited in the petition as an aligned pending case).

3. `uv run fedcourts query --court scotus --docket-number 20-618`
   - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: Returned 1 row (`scotus/72467581`, *Kelly Georgene Routten v. John Tyler Routten*, docket `20-618`, originating from the Supreme Court of North Carolina, `disposition: "denied"` on `2020-12-14`, `distribution_count: 2`, `salience_score: 0.083`).

4. `uv run fedcourts query --court scotus --merits-judgment any --case-name Mirabelli --limit 5`
   - Transfer line: `ranged corpus reads: 119 GET(s), 31195136 byte(s)`
   - Result: Returned 0 rows (`note:` no judged merits row matched in scope; *Mirabelli v. Bonta*, No. 25A810, was a per curiam emergency-application vacatur rather than a cert-docket argued merits judgment).

5. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 5`
   - Transfer line: `ranged corpus reads: 9 GET(s), 2293760 byte(s)`
   - Result: Returned 5 recent December 2026 SCOTUS denial rows (`scotus/9526000857` *Janet Pidge v. Maura Healey*, `scotus/9526000861` *Julie Russell v. Bruce Calder*, and 3 additional recent 2020s denials).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="Mirabelli v. Bonta", fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "opinions", "snippet"], num_results=5)`
   - Result: Returned 1 cluster (`cluster_id: 10802600`, *Mirabelli v. Bonta*, 146 S. Ct. 797, No. 25A810, decided `2026-03-02`, including per curiam lead opinion `11554598` and concurring/dissenting opinions).

2. `mcp_courtlistener_search(type="o", case_name="International Partners for Ethical Care", fields=["caseName", "court_id", "dateFiled", "citation", "docketNumber", "cluster_id", "snippet"], num_results=5)`
   - Result: Returned 2 Ninth Circuit clusters in No. 24-3661: *International Partners for Ethical Care Inc v. Inslee*, 146 F.4th 840 (`2025-07-25`, `cluster_id: 10641209`) and *International Partners for Ethical Care Inc v. Ferguson*, 161 F.4th 604 (`2025-12-05`, `cluster_id: 10748295`).

3. `mcp_courtlistener_read_document(opinion_id=11554598, chunk_index=0, chunk_size=12000)`
   - Result: Read chunk 0 of the per curiam opinion in *Mirabelli v. Bonta*, 146 S. Ct. 797 (2026), vacating the Ninth Circuit's stay of a permanent injunction against California public-school student gender-transition parental-nondisclosure policies.

4. `mcp_courtlistener_read_document(opinion_id=11554599, chunk_index=0, chunk_size=8000)`
   - Result: Read chunk 0 of Justice Barrett's concurrence (joined by Chief Justice Roberts and Justice Kavanaugh) in *Mirabelli v. Bonta*, 146 S. Ct. at 804.

5. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=10641209, fields=["id", "case_name", "sub_opinions", "syllabus"])`
   - Result: Returned sub-opinion URLs (`11846673` and `11107796`) for *International Partners for Ethical Care Inc v. Inslee* (146 F.4th 840).

6. `mcp_courtlistener_search(type="o", q=""T. Matthew Phillips"")`
   - Result: Returned 3 California appellate opinions involving petitioner's counsel T. Matthew Phillips, including *Brown v. Smith*, 24 Cal. App. 5th 1135 (2018), and *N.D. v. Superior Court*, No. G066061 (Cal. Ct. App. 4th Dist., Div. 3, Jan. 20, 2026, `opinion_id: 11243582`).

7. `mcp_courtlistener_read_document(opinion_id=11107796, chunk_index=0, chunk_size=8000)`
   - Result: Returned `"error": "No text is available for this document."`

8. `mcp_courtlistener_read_document(opinion_id=11243582, chunk_index=0, chunk_size=8000)`
   - Result: Read chunk 0 of *N.D. v. Superior Court*, No. G066061 (Cal. Ct. App. Jan. 20, 2026), published opinion issuing sanctions against counsel T. Matthew Phillips in a California family-court writ proceeding.

9. `mcp_courtlistener_read_document(opinion_id=11846673, chunk_index=0, chunk_size=8000)`
   - Result: Read chunk 0 of Judge M. Smith's panel opinion in *International Partners for Ethical Care Inc. v. Inslee*, 146 F.4th 840 (9th Cir. 2025), confirming the appeal concerned Article III standing to challenge three Washington transgender-youth mental-health and shelter statutes.

10. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=10748295, fields=["id", "case_name", "sub_opinions"])`
    - Result: Returned sub-opinion URLs (`11839829`, `11839830`, `11839831`, `11214880`) for *International Partners for Ethical Care Inc v. Ferguson* (161 F.4th 604).

11. `mcp_courtlistener_search(type="d", court="scotus", atty_name="T. Matthew Phillips", filed_before="2026-10-01", fields=["caseName", "docketNumber", "dateFiled", "dateTerminated"], num_results=10)`
    - Result: Returned 0 Supreme Court RECAP dockets prior to October 2026.

12. `mcp_courtlistener_read_document(opinion_id=11839829, chunk_index=0, chunk_size=4000)`
    - Result: Read the full 627-character Ninth Circuit order denying panel rehearing and rehearing en banc in *International Partners for Ethical Care Inc. v. Ferguson*, 161 F.4th 604 (9th Cir. Dec. 5, 2025).

## 3. Web Searches

None attempted.
