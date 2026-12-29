# Retrieval Log — `scotus/9526000921` (`evt-order-response-requested-disposition`)

Mode: `forward` (`DECIDED_BEFORE` unset; `context.mode = "forward"`).

## 1. Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 20`
   - Stderr: `ranged corpus reads: 48 GET(s), 12386304 byte(s)`
   - Returned 20 OT2026 SCOTUS granted petitions and substantive interim applications (including `26A560` *Mullin v. Friends of the Ruidosa Church*, `26A512` *Scanlan v. Coalition for Open Democracy*, and `26A476` *FCC v. Brown*, confirming recent referral, response-requested, and amicus-count patterns on federal applications).
2. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 15`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 15 recent SCOTUS denied applications (`26A859`, `26A886`, etc.).
3. *(Attempted local SQLite inspection before noticing remote ranged blob)*: `python -c 'import sqlite3; sqlite3.connect("corpus/corpus.db")...'` — failed with `sqlite3.OperationalError: no such table: cases` because the cell reads the remote corpus via HTTP ranged reads rather than a pulled local file; immediately removed the empty `corpus/corpus.db` file.
4. `uv run fedcourts query --court scotus --attorney "D. John Sauer" --disposition denied --limit 25` and `--disposition granted --limit 25`
   - Failed (exit code 2): `No such option: --attorney` (`fedcourts query` does not expose an `--attorney` flag).
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted-in-part --limit 25`
   - Stderr: `ranged corpus reads: 1112 GET(s), 291307520 byte(s)`
   - Returned 0 rows because top-level `disposition` records `granted` or `denied` while partial interim grants live in `interim_reading: "granted-in-part"`.
6. `uv run fedcourts query --court scotus --docket-number 25A103`
   - Stderr: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
   - Returned `scotus/71168440`, *National Institutes of Health, et al. v. American Public Health Association, et al.* (`interim_reading: "granted-in-part"`, `referred_to_court: true`, `amicus_briefs: 2`, `originating_court: "ca1"`).
7. `uv run fedcourts query --court scotus --era 2020s --disposition denied --include-applications --limit 40` (filtered in shell for federal captions)
   - Stderr: `ranged corpus reads: 34 GET(s), 8814592 byte(s)` (printed ahead of pipe; pipe matched 0 rows in top-40 most recent denials, which were private/pro se applications).
8. `uv run fedcourts query --court scotus --docket-number 25A539`, `--docket-number 25A443`, `--docket-number 25A312`
   - Stderr:
     - `25A539`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` — *Rollins v. Rhode Island State Council of Churches* (`withdrawn`, `amicus_briefs: 3`, D.R.I./CA1 SNAP funding stay application).
     - `25A443`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` — *Trump v. Illinois* (`denied`, `referred_to_court: true`, `response_requested: true`, `amicus_briefs: 12`).
     - `25A312`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` — *Trump v. Cook* (`denied` / deferred, `referred_to_court: true`, `amicus_briefs: 11`).

## 2. CourtListener MCP Calls

1. `search(type="o", case_name="National Alliance to End Homelessness")` — 1 result: D.R.I. FY2025 CoC preliminary-injunction opinion (`827 F. Supp. 3d 281`, opinion ID `11565563`, Dec. 19, 2025).
2. `search(type="o", case_name="Washington v. Department of Housing and Urban Development")` — 4 results, including First Circuit FY2025 stay-denial opinion *State of Washington v. U.S. Department of Housing & Urban Development*, `171 F.4th 473` (1st Cir. Apr. 1, 2026, opinion ID `11830723`).
3. `search(type="d", case_name="National Alliance to End Homelessness", court=["rid", "ca1"])` — 4 dockets: CA1 `26-2354` (`docket_id: 75244401`), CA1 `26-1923` (`docket_id: 74650565`), D.R.I. `1:26-cv-00436` (`docket_id: 73568402`), CA1 `26-1218` (`docket_id: 72353448`).
4. `search(type="o", court="scotus", case_name="League of Women Voters", filed_after="2025-01-01")` — 2 results for *Department of Homeland Security v. League of Women Voters*, `609 U.S. 1087` (No. 26A308, Sept. 25, 2026, opinion ID `11451385`).
5. `search(type="o", court="scotus", case_name="Trump v. California", filed_after="2025-01-01")` — 2 results for *Trump v. California*, `609 U.S. 1032` (No. 26A124, Aug. 24, 2026, opinion ID `11424433`).
6. `search(type="r", court="rid", docket_number="26-cv-00436", order_by="entry_date_filed desc")` — failed field-filter warning on RECAP docket-level fields (`description, document_number...` invalid on `type="r"` top-level filter), returned docket `73568402`.
7. `call_endpoint(endpoint_id="docket-entries", query={"docket": 75244401, ...})` — retrieved recent entries in CA1 No. 26-2354, including the December 21, 2026 unanimous stay-denial order (Judges Montecalvo, Aframe, and Dunlap), the December 21 order accepting Members of Congress amicus brief, and both sides' December 16, 2026 supplemental briefs on Section 175 of H.R. 1520.
8. `search(type="o", citation="192 F.4th 39")` — 0 results.
9. `read_document(opinion_id=11451385, chunk_index=[0, 1])` — read *DHS v. League of Women Voters*, 609 U.S. 1087 (2026) (stay order and Justice Sotomayor's dissent).
10. `read_document(opinion_id=11424433, chunk_index=[0, 1])` — read *Trump v. California*, 609 U.S. 1032 (2026).
11. `call_endpoint(endpoint_id="docket-entries", query={"docket": 73568402, "order_by": "-entry_number", ...})` — retrieved D.R.I. `1:26-cv-00436` entries including December 3, 2026 text order modifying deadlines.
12. `call_endpoint(endpoint_id="docket-entries", query={"docket": 75244401, "order_by": "-date_filed", ...})` — listed all 30 most recent docket entries in CA1 No. 26-2354.
13. `search(type="o", court="ca1", case_name="National Alliance to End Homelessness", filed_after="2026-01-01")` — 0 indexed opinion clusters under that exact caption (published under *Washington v. HUD*).
14. `read_document(opinion_id=11830723, chunk_index=[0, 1, 2])` — read *Washington v. HUD*, `171 F.4th 473` (1st Cir. Apr. 1, 2026).
15. `get_endpoint_item(endpoint_id="docket-entries", item_id=488996043)` — retrieved metadata and document ID (`505001850`) for Plaintiffs-Appellees' December 11, 2026 Opposition to Emergency Motion for Stay Pending Appeal in CA1 No. 26-2354.
16. `call_endpoint(endpoint_id="docket-entries", query={"docket": 73568402, "date_filed__gte": "2026-11-15", "order_by": "-date_filed", ...})` — retrieved post-judgment D.R.I. entries from November 20 through December 28, 2026 (including ECF No. 50 summary-judgment order and ECF No. 69 Plaintiffs' December 28 Emergency Motion to Enforce Judgment Requirement to Make Tier 1 Awards, responses due Jan. 11, 2027).
17. `call_endpoint(endpoint_id="docket-entries", query={"docket": 74650565, "order_by": "-date_filed", ...})` — retrieved September 2026 CA1 No. 26-1923 administrative-stay remand entries.
18. `search(type="o", court="scotus", case_name="Department of Education v. California", filed_after="2025-01-01")` — 2 results for *Department of Education v. California*, `604 U.S. 650` (2025).
19. `search(type="o", court="scotus", q='"application for stay"', filed_after="2026-07-01", order_by="dateFiled desc")` — 14 results covering OT2026 SCOTUS stay opinions/orders (*Mullin v. Friends of the Ruidosa Church*, `26A560`; *FCC v. Brown*, `26A476`; *DHS v. League of Women Voters*, `26A308`; *National Park Service v. National Trust for Historic Preservation*, `26A203`; *Trump v. California*, `26A124`).
20. `call_endpoint(endpoint_id="docket-entries", query={"docket": 73568402, "entry_number": 50, ...})` and `entry_number: 69` — retrieved entry IDs `486432246` and `490486428`.
21. `search(type="o", court="scotus", case_name="American Public Health Association", filed_after="2025-01-01")` — 0 results under unabbreviated "Association".
22. `read_document(opinion_id=11525671, chunk_index=[0, 1])` — read *Mullin v. Friends of the Ruidosa Church* (No. 26A560, Nov. 9, 2026).
23. `read_document(opinion_id=11430669, chunk_index=[0, 1])` — read *National Park Service v. National Trust for Historic Preservation* (No. 26A203, Aug. 2026).
24. `search(type="o", court="scotus", citation="606 U.S. 998")` — 0 results (preliminary-print page not yet split in citation index).
25. `call_endpoint(endpoint_id="recap-documents", query={"docket_entry": 486432246, ...})` and `docket_entry: 490486428` — obtained `recap_document_id: 502340632` (59-page Nov. 20, 2026 Memorandum and Order) and `recap_document_id: 506535493` (15-page Dec. 28, 2026 Motion to Enforce).
26. `read_document(recap_document_id=502340632, chunk_index=[0, 1, 2, 10, 11])` and `chunk_index=[3, 4, 12, 13, 14]` — read District Judge McElroy's November 20, 2026 Memorandum and Order (holdings, severability, and 4-part injunction).
27. `read_document(recap_document_id=506535493, chunk_index=[0, 1])` — read Plaintiffs' December 28, 2026 Motion to Enforce Judgment Requirement to Make Tier 1 Awards in D.R.I. (showing HUD's Dec. 23 statement regarding May 2027 award timing and responses due Jan. 11, 2027).
28. `search(type="o", court="scotus", case_name="National Institutes of Health", filed_after="2025-01-01")` and `q='"American Public Health"'` — returned *Mullin* (`11525671`), citing *NIH v. American Public Health Assn.*, 606 U.S. 998 (2025).
29. `read_document(recap_document_id=505001850, chunk_index=[0, 1, 2, 3])` — read Plaintiffs-Appellees' December 11, 2026 First Circuit stay opposition (irreparable harm, Dec. 17 application closure, and APA/statutory arguments).
30. `search(type="o", court="scotus", docket_number="25A103")` and `q='"25A103"'` — 0 results.
31. `search(type="o", court="scotus", q='"application for stay" AND ("Department" OR "Trump" OR ...)', filed_after="2025-07-01")` and `get_more_results(query_id="f796e9a7")` — retrieved 31 recent SCOTUS stay orders from July 2025–November 2026.
32. `read_document(opinion_id=11501811, chunk_index=[0])` — read *FCC v. Brown* (No. 26A476, Oct. 14, 2026).
33. `read_document(opinion_id=11243407, chunk_index=[0, 1])` and `read_document(opinion_id=11819109, chunk_index=[0, 1])` — checked cited clusters from *Mullin* (*FCC v. Consumers' Research*, 606 U.S. 656 (2025), and *Biden v. Nebraska*, 600 U.S. 477 (2023)).

## 3. Web Lookups

1. `web_fetch` on `https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/26a921.html` — verified live Supreme Court docket for `26A921` as of December 29, 2026: confirmed only two entries exist (Dec. 28, 2026 application submitted to Justice Jackson with separately uploaded appendix PDF; Dec. 28, 2026 response requested by Justice Jackson due Jan. 4, 2027 at 2 p.m. EST; no administrative stay entered and case remains pending). No web search or forecast site was queried.
