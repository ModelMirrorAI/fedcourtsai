# Retrieval Log — `scotus/9026000379` (`evt-petition-disposition`)

Mode: `forward` (unrestricted pre-decision retrieval; no forecasts, prediction markets, or commentary odds queried or encountered).

## 1. Corpus Lookups (`fedcourts` CLI)

1. `uv run fedcourts paths --court "scotus" --docket "9026000379" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Transfer: none (metadata/CLI help).
   - Returned: cell paths and `fedcourts query` flag specification.
2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
   - Transfer: `ranged corpus reads: 44 GET(s), 11534336 byte(s)`
   - Returned: 15 recent OT2026 granted SCOTUS cert petitions for baseline comparison.
3. `uv run fedcourts query --court scotus --docket-number 25-886`
   - Transfer: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Returned: `scotus/73280386`, *Kenneth Genalo, Director of the New York Field Office of U.S. Immigration and Customs Enforcement, et al. v. Carol Williams Black, et al.* (`disposition: "dismissed"`, `date_cert_granted: "2026-06-15"`, `date_decided: "2026-09-11"`).
4. `uv run fedcourts query --court scotus --era 2020s --include-open --limit 25`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned: 25 recent SCOTUS rows (primarily December 2026 `26A...` applications).
5. `uv run fedcourts open-events --court scotus --limit 30`
   - Transfer: none.
   - Result: CLI error (`No such option: --limit`, exit code 2).
6. `uv run fedcourts open-events --help && uv run fedcourts open-events --court scotus`
   - Transfer: none.
   - Result: Printed `--help` showing `open-events` requires `--docket` or `--docket-number` for a single case.
7. `uv run fedcourts query --court scotus --party "Genalo" --include-open --limit 20`
   - Transfer: none.
   - Result: CLI error (`No such option: --party`, exit code 2).
8. `uv run fedcourts query --court scotus --era 2020s --disposition dismissed --limit 15`
   - Transfer: `ranged corpus reads: 2 GET(s), 524288 byte(s)`
   - Returned: 15 recent dismissed SCOTUS cert petitions in the 2020s era.
9. `uv run fedcourts query --court scotus --attorney "D. John Sauer" --era 2020s --limit 25`
   - Transfer: none.
   - Result: CLI error (`No such option: --attorney`, exit code 2).
10. Combined prior lookup batch:
    - `uv run fedcourts query --court scotus --docket-number 21-401` -> `ranged corpus reads: 17 GET(s), 4456448 byte(s)`; returned *ZF Automotive US, Inc., et al. v. Luxshare, Ltd.* (`scotus/63181156`, cert before judgment granted after dismissal of *Servotronics*).
    - `uv run fedcourts query --court scotus --merits-judgment any --case-name Arteaga-Martinez --limit 5` -> `ranged corpus reads: 1 GET(s), 262144 byte(s)` (Wait/cached merits slice read; returned *Johnson v. Arteaga-Martinez*).
    - `uv run fedcourts query --court scotus --merits-judgment any --case-name Jennings --limit 5` -> warm cache / merits prior lookup for *Jennings v. Rodriguez*.
    - `uv run fedcourts query --court scotus --merits-judgment any --case-name Preap --limit 5` -> warm cache / merits prior lookup for *Nielsen v. Preap*.
11. `uv run fedcourts query --court scotus --docket-number 25-1415`
    - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
    - Returned: `scotus/73529868`, *Matthew Putra, Director of the Detroit Field Office of U.S. Immigration and Customs Enforcement v. Juan Manuel Lopez-Campos* (open SG petition from CA6 on 8 U.S.C. § 1225(b)(2)(A)).
12. Relist-count check on `21-401` and recent 2020s grants:
    - `uv run fedcourts query --court scotus --docket-number 21-401` -> `ranged corpus reads: 0 GET(s), 0 byte(s)` (`distribution_count: 3`).
    - `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 30` -> `ranged corpus reads: 42 GET(s), 11010048 byte(s)`; showed 9 of 9 recent OT2026 federal-petitioner cert grants had `distribution_count >= 2`.

## 2. CourtListener MCP Lookups

1. `get_endpoint_item(endpoint_id="dockets", item_id=73412762, fields=[..., "originating_court_information", ...])`
   - Result: validation error (`Invalid fields: ['originating_court_information']`).
2. `call_endpoint(endpoint_id="docket-entries", num_results=50, query={"docket": 73412762, "fields": ["id", "entry_number", "date_filed", "description"]})`
   - Returned: 22 docket entries in CA2 No. 26-1396 (*C. v. Noem*), including Government's September 2, 2026 motion for summary affirmance (Entry 17), Appellee D.C.'s September 17, 2026 response/motion for summary affirmance (Entry 18), letter exchanges (Entries 19–21), and September 22, 2026 SCOTUS cert filing notice (Entry 22).
3. `get_endpoint_item(endpoint_id="dockets", item_id=73412762, fields=["id", "case_name", "docket_number", "court_id", "date_filed", "date_terminated", "date_last_filing", "nature_of_suit", "cause", "appeal_from_str", "panel_str"])`
   - Returned: CA2 *C. v. Noem*, No. 26-1396, appeal from SDNY, filed 2026-05-20, `date_terminated: null`, `date_last_filing: "2026-09-22"`.
4. `call_endpoint(endpoint_id="recap-documents", num_results=30, query={"docket_entry__docket": 73412762, "fields": [..., "docket_entry", ...]})`
   - Result: validation error (`Invalid value 'docket_entry' for fields`).
5. `call_endpoint(endpoint_id="recap-documents", num_results=30, query={"docket_entry__docket": 73412762, "fields": ["id", "document_number", "attachment_number", "description", "is_available", "page_count"]})`
   - Returned: 22 CA2 RECAP document stubs (all `is_available: false`).
6. `search(type="o", case_name="Genalo", filed_after="2026-03-01", filed_before="2026-04-01", num_results=10)`
   - Returned: 1 unrelated EDNY opinion (*Giovanni Ilma Zapata v. Kenneth Genalo*, 825 F. Supp. 3d 114 (E.D.N.Y. Mar. 12, 2026)).
7. `search(type="d", court="nysd", party_name="Genalo", q=""Paul Arteta" OR "Coffrin-St. Julien"", filed_after="2025-01-01", num_results=15)`
   - Returned: 62 SDNY habeas dockets involving ICE NYC / Orange County / Bronx Defenders.
8. `search(type="o", court="nysd", q=""1226(c)" "Genalo"", filed_after="2026-03-15", filed_before="2026-03-25", num_results=10)`
   - Returned: *D.C. v. Kristi Noem*, 825 F. Supp. 3d 309 (S.D.N.Y. Mar. 20, 2026) (No. 26 Civ. 1833 (PAE), Judge Engelmayer), `opinion_id: 11570555`, stub `docket_id: 75190142`.
9. `read_document(opinion_id=11570555)`
   - Result: HTTP 429 rate-limit throttle (`25/min`).
10. `call_endpoint(endpoint_id="docket-entries", num_results=40, query={"docket": 75190142, "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Result: HTTP 429 rate-limit throttle (`25/min`).
11. `read_document(opinion_id=11570555)` (retry after cooldown)
    - Returned: full opinion text (`total_chars: 85342`).
12. `call_endpoint(endpoint_id="docket-entries", ..., wait_for_previous=true)`
    - Result: tool argument error (`wait_for_previous` not accepted on MCP tool schema).
13. `call_endpoint(endpoint_id="docket-entries", num_results=40, query={"docket": 75190142, "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Returned: empty `results: []` (confirming `75190142` is the published-opinion stub docket).
14. `search(type="r", court="nysd", docket_number="1833", filed_after="2026-03-01", num_results=5)`
    - Returned: located actual SDNY RECAP docket `72370811` (*C. v. Noem*, `1:26-cv-01833-PAE`).
15. `call_endpoint(endpoint_id="docket-entries", num_results=40, query={"docket": 72370811, "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Returned: entries 1–33 of SDNY `1:26-cv-01833-PAE` (through September 2, 2026), including post-opinion bond-hearing letters (Entries 25–28) and May 19, 2026 Notice of Appeal (Entry 29).
16. `read_document(opinion_id=11570555, chunk_index=[9, 10], chunk_size=8000)`
    - Returned: conclusion, compliance order, and footnotes of Judge Engelmayer's opinion.
17. `call_endpoint(endpoint_id="recap-documents", num_results=15, query={"docket_entry__docket": 72370811, "document_number__gte": 22, ...})`
    - Result: HTTP 429 rate-limit throttle (`25/min`).
18. `read_document(opinion_id=11570555, chunk_index=[1, 2, 3, 4], chunk_size=8000)`
    - Returned: immigration-court timeline, February 12, 2026 IJ mental-incompetency finding and *sine die* adjournment, and legal standard.
19. `read_document(opinion_id=11570555, chunk_index=[0, 5, 6, 7, 8], chunk_size=8000)`
    - Returned: background facts, criminal convictions, medical/psychiatric record, and *Black v. Decker* multi-factor application.
20. `call_endpoint(endpoint_id="recap-documents", num_results=15, query={"docket_entry__docket": 72370811, "document_number__gte": 23, "fields": ["id", "document_number", "description", "is_available", "page_count"]})`
    - Returned: RECAP metadata for documents 23–33; showed Document 28 (`id: 474359428`) available.
21. `read_document(recap_document_id=474359428)`
    - Returned: SDNY Document 28 (March 31, 2026 AUSA letter and April 1, 2026 endorsement confirming D.C. was released on March 31, 2026 upon posting bond).
22. `search(type="o", court="ca8", case_name="Banyee", num_results=5)`
    - Returned: *Banyee v. Garland*, 115 F.4th 928 (8th Cir. 2024), and *Banyee v. Bondi*, 131 F.4th 823 (8th Cir. 2025) (rehearing en banc denied), confirming the Eighth Circuit's square rejection of *Black v. Decker* and *German Santos*.

## 3. Web Searches (`websearch` MCP) and Official Page Fetches (`web_fetch`)

1. `web_search(query='site:justice.gov "Genalo" "D.C." OR "26-379"')` -> returned OSG brief page `https://www.justice.gov/osg/brief/genalo-v-dc` and SG petition PDF `https://www.justice.gov/sites/default/files/2026-09/d.c._pet_final.pdf` with Questions Presented snippet referencing *Genalo v. Black*, No. 25-886.
2. `web_search(query='site:justice.gov "Genalo"')` -> returned SG merits brief in *Genalo v. Keisy G.M.* (`25-886tsunitedstates.pdf`), `Genalo v. D.C.`, and `Raycraft v. Lopez-Campos`.
3. `web_search(query='site:justice.gov "25-886" "1226(c)"')` -> returned exact two Questions Presented in No. 25-886 and `d.c._pet_final.pdf`.
4. `web_fetch(url='https://www.justice.gov/osg/brief/genalo-v-dc')` -> extracted OSG filing metadata (filed Sep 21, 2026).
5. `web_fetch(url='https://www.justice.gov/sites/default/files/2026-09/d.c._pet_final.pdf')` -> returned empty output (raw PDF binary not extracted by `web_fetch`).
6. `web_fetch(url='https://www.supremecourt.gov/docket/docketfiles/html/public/26-379.html')` -> confirmed live Supreme Court docket entries match provisioned Dec 23 snapshot (no SG reply brief or order docketed after Dec 22 distribution).
7. `web_search(query='site:justice.gov "Genalo v. Black" "moot" OR "1226(c)"')` -> returned QP snippet from `d.c._pet_final.pdf` confirming identical QPs to *Black*.
8. `web_search(query='site:justice.gov "certiorari before judgment" "D.C." "Genalo" "1226(c)"')` -> returned cover/counsel and QP snippets from `d.c._pet_final.pdf`.
9. `web_search(query='site:justice.gov "26-379" OR "Paul Arteta" "D.C." "1226(c)"')` -> returned prior SG § 1226(c) briefs (*Preap*, *Jennings*).
10. `web_search(query='site:supremecourt.gov/docket/docketfiles "Genalo" OR "Raycraft"')` -> returned Supreme Court docket `25-886.html` (*Genalo v. Black*).
11. `web_search(query='site:justice.gov "1833" "D.C." "1226(c)" OR "Dominican Republic" "Genalo"')` -> returned snippets from `d.c._pet_final.pdf` and `25-886tsunitedstates.pdf`.
12. `web_search(query='site:justice.gov "summary affirmance" "D.C." "Genalo" OR "moot" "25-886"')` -> returned Appendix table of contents from `d.c._pet_final.pdf`.
13. `web_search(query='site:justice.gov "d.c._pet_final" OR ("March 20, 2026" "1226(c)" "bond hearing")')` -> returned prior SG § 1226(c) briefs.
14. `web_fetch(url='https://www.supremecourt.gov/docket/docketfiles/html/public/25-886.html')` -> returned complete docket timeline of No. 25-886 (record requested June 1, 2026; granted June 15, 2026 with mootness question; set for October 13, 2026 argument; dismissed September 11, 2026 under Rule 46.1).
15. `web_search(query='site:justice.gov/sites/default/files/2026-09/ "D.C." OR "Genalo"')` -> returned Parties block from `d.c._pet_final.pdf`.
16. `web_search(query='site:supremecourt.gov/docket/docketfiles "25-886" OR "Black v. Decker" OR "103 F.4th 133"')` -> confirmed no other pending SCOTUS docket references `25-886` or `Black v. Decker`.
17. `web_search(query='site:justice.gov/osg/brief "1226" OR "Genalo" OR "Bondi" OR "Noem" OR "Mullin" "Petition for Writ of Certiorari"')` -> confirmed *Genalo v. D.C.* is the only Fall 2026 OSG cert petition on § 1226(c).
18. `web_search(query='site:justice.gov/sites/default/files/2026-09/d.c._pet_final.pdf "bond" OR "moot" OR "vehicle" OR "judgment"')` -> returned SG's non-mootness analysis citing *Nielsen v. Preap*, 586 U.S. 392, 403 (2019), and footnote 5 noting DHS's BIA appeal of the IJ bond decision.
19. `web_search(query='site:justice.gov/sites/default/files/2026-09/d.c._pet_final.pdf "Rule 11" OR "this Term" OR "before judgment" OR "removal proceedings"')` -> returned Table of Contents of `d.c._pet_final.pdf`.
20. `web_search(query='site:justice.gov/sites/default/files/2026-12/ "Genalo" OR "26-379" OR "1226(c)"')` -> 0 results (no December 2026 OSG reply PDF published).
21. `web_search(query='site:justice.gov "26-379"')` -> no OSG filings matching `"26-379"`.
22. `web_search(query='site:justice.gov/sites/default/files/2026-09/d.c._pet_final.pdf "18" "Rule 11" OR "imperative public importance" OR "summary affirmance"')` -> returned SG's Rule 11 cert-before-judgment argument citing *ZF Automotive US, Inc. v. Luxshare, Ltd.* and noting respondent agreed to summary affirmance in CA2.
23. `web_search(query='site:justice.gov/sites/default/files/2026-09/d.c._pet_final.pdf "ZF Automotive" OR "20" "21" "22" "vehicle" OR "incompetent" OR "Board"')` -> returned Table of Authorities citations to *Servotronics*, *ZF Automotive*, and *Munsingwear*.
24. `web_search(query='"Raycraft v. Lopez-Campos" OR ("26-379" "Genalo") -fedcourts -fedcourtsai -polymarket -kalshi -metaculus -forecast -odds')` -> confirmed *Lopez-Campos v. Raycraft* (No. 25-1415) involves 8 U.S.C. § 1225(b)(2)(A) rather than § 1226(c).
