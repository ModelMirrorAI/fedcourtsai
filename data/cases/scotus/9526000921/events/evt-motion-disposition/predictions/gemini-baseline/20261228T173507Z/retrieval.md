# Retrieval Log (`scotus/9526000921` / `evt-motion-disposition`)

Mode: `forward` (`snapshot_date: 2026-12-28`, `cut_kind: arrival-position`). All external queries sought corpus priors, lower-court decisions and filings in the underlying litigation, official docket status, and Supreme Court emergency-docket precedents; no forecasts or prediction markets for this case were queried.

## 1. `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court scotus --docket 9526000921 --event evt-motion-disposition --role predictor`
   - Stderr ranged reads: none (path resolution).
   - Returned case, corpus, and event paths.
2. `uv run fedcourts query --help` (also run once redirected to a temp file and once piped to `grep` to inspect the full option list)
   - Stderr ranged reads: none.
   - Inspected supported filter flags (`--court`, `--docket-number`, `--era`, `--disposition`, etc.).
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 20`
   - Stderr: `ranged corpus reads: 47 GET(s), 12320768 byte(s)`
   - Returned 20 recent 2020s SCOTUS granted rows (predominantly cert grants).
4. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 20`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 20 recent 2020s SCOTUS denied rows, including recent private stay denials (`26A859`, `26A886`).
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted-in-part --limit 50`
   - Stderr: `ranged corpus reads: 1111 GET(s), 291241984 byte(s)`
   - Returned 0 rows because partial interim grants carry `interim_reading: "granted-in-part"` rather than top-level `disposition: "granted-in-part"`.
6. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 80`
   - Stderr: `ranged corpus reads: 50 GET(s), 13107200 byte(s)`
   - Filtered to `application_kind == "substantive"`; returned recent OT2025–OT2026 stay grants including `26A560` (*Mullin v. Friends of the Ruidosa Church*), `26A476` (*FCC v. Brown*), `26A406` (*DHS v. D.V.D.*), `26A308` (*DHS v. League of Women Voters*), `26A203` (*National Park Service v. National Trust*), and `26A124` (*Trump v. California*).
7. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 250`
   - Stderr: `ranged corpus reads: 27 GET(s), 7077888 byte(s)`
   - Filtered for federal substantive applications; 0 matches within the 250 most recent denied rows (dominated by cert denials and private applications).
8. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 1000`
   - Failed with exit code 1 (`--limit` above maximum allowed); no ranged reads.
9. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 200`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 10 recent denied/moot private substantive applications (`26A808`–`26A891`).
10. `uv run fedcourts query --court scotus --docket-number 26A841`
    - Stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
    - Returned pending SG stay application *Mullin v. National TPS Alliance* (`response_filed_at: 2026-12-18`, `response_requested: false`, `amicus_briefs: 2`).
11. `uv run fedcourts query --court scotus --docket-number 26A305` and `uv run fedcourts query --court scotus --docket-number 26A416`
    - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)` (both calls)
    - Returned denied OT2026 SG stay applications *USPS v. California* (`26A305`) and *Trump v. Kingdom* (`26A416`).
12. `uv run fedcourts query --court scotus --docket-number 24A831`, `uv run fedcourts query --court scotus --docket-number 25A269`, and `uv run fedcourts query --court scotus --docket-number 25A103`
    - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (`24A831`); `0 GET(s), 0 byte(s)` (`25A269` and `25A103`)
    - Returned *Department of State v. AIDS Vaccine Advocacy Coalition* (`24A831`, denied; `25A269`, granted) and *National Institutes of Health v. American Public Health Ass'n* (`25A103`, `interim_reading: "granted-in-part"`).
13. `uv run fedcourts query --court scotus --docket-number <d>` for `26A560`, `26A476`, `26A406`, `26A308`, `26A305`, `26A416`, `26A203`, `26A124` (looped over 8 dockets)
    - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)` on each of the 8 calls
    - Extracted `response_requested`, `response_filed_at`, `referred_to_court`, and `amicus_briefs` across all 8 OT2026 SG stay applications to calibrate the three `interim-v3` ladder increment claims.

## 2. CourtListener MCP Lookups (`courtlistener`)

1. `search(type="o", case_name="National Alliance to End Homelessness v. Department of Housing")` -> 0 results.
2. `search(type="o", case_name="Washington v. Department of Housing and Urban Development")` -> 4 results, including *State of Washington v. U.S. Department of Housing and Urban Development*, 171 F.4th 473 (1st Cir. Apr. 1, 2026) (`cluster_id: 10831476`, `opinion_id: 11830723`).
3. `search(type="o", court="scotus", case_name="League of Women Voters", filed_after="2025-01-01")` -> 2 results, *DHS v. League of Women Voters*, 609 U.S. 1087 (Sept. 25, 2026) (`26A308`, `opinion_id: 11451385`).
4. `search(type="o", court=["rid", "ca1"], q='"Continuum of Care" "11386a"', filed_after="2026-06-01")` -> 0 results.
5. `search(type="d", court="rid", case_name="National Alliance to End Homelessness")` -> 4 dockets, locating D.R.I. `1:26-cv-00436` (`docket_id: 73568402`).
6. `search(type="o", court="scotus", q='"ON APPLICATION FOR STAY"', filed_after="2025-03-01", num_results=20)` -> 13 SCOTUS 2025–2026 stay opinions (*NRCC v. Brown*, *FCC v. Brown*, *DHS v. League of Women Voters*, *NPS v. National Trust*, *Trump v. California*, etc.).
7. `search(type="rd", court="rid", docket_number="1:26-cv-00436", entry_date_filed_after="2026-11-15", num_results=20)` -> 37 RECAP documents (20 returned, including Dkt. 60, Dkt. 65, and Dkt. 69).
8. `search(type="o", citation="192 F.4th 39")` -> 0 results.
9. `search(type="o", court="scotus", q='"grant" "Tucker Act" OR "Department of Education v. California" OR "National Institutes of Health"', filed_after="2025-03-01", num_results=20)` -> 219 matches (broad keyword hits).
10. `get_more_results(query_id="ee209af3", num_results=20)` -> remaining 17 D.R.I. RECAP filings, locating Dkt. 50 Nov. 20, 2026 Memorandum & Order (`recap_document_id: 502340632`).
11. `read_document(recap_document_id=503612784, chunk_index=[0,1,2], chunk_size=8000)` -> Plaintiffs' Dec. 2, 2026 D.R.I. response opposing emergency stay.
12. `read_document(recap_document_id=506535493)` -> Plaintiffs' Dec. 28, 2026 D.R.I. emergency motion to enforce Tier 1 award requirement.
13. `read_document(recap_document_id=503912384)` -> Chief Judge McElroy's Dec. 4, 2026 D.R.I. Order denying stay and adopting modified Dec. 11 / Jan. 5 deadlines.
14. `read_document(opinion_id=12105603, chunk_index=[0,1], chunk_size=8000)` -> *FCC v. Brown*, 610 U.S. 1 (Oct. 14, 2026) (`26A476`).
15. `read_document(opinion_id=11451385, chunk_index=[0,1], chunk_size=8000)` -> *DHS v. League of Women Voters*, 609 U.S. 1087 (Sept. 25, 2026) (`26A308`, per curiam).
16. `read_document(opinion_id=11424433, chunk_index=[0,1], chunk_size=8000)` -> *Trump v. California*, 609 U.S. 1032 (Aug. 24, 2026) (`26A124`, per curiam).
17. `search(type="o", court="scotus", q='"application for stay" AND ("denied" OR "granted in part")', filed_after="2025-07-01", num_results=20)` -> 47 results.
18. `read_document(recap_document_id=502340632, chunk_index=[0,14,15], chunk_size=8000)` -> failed with tool error (`chunk_index [15]` out of range for 15-chunk document `0..14`).
19. `read_document(recap_document_id=502340632, chunk_index=[0,1,13,14], chunk_size=8000)` -> Nov. 20, 2026 D.R.I. Memorandum & Order (intro, standing, arbitrary-and-capricious / remedial order).
20. `read_document(opinion_id=11430669, chunk_index=[0,1], chunk_size=8000)` -> *National Park Service v. National Trust for Historic Preservation*, 609 U.S. 1068 (Aug. 31, 2026) (`26A203`).
21. `search(type="o", citation="145 S. Ct. 2618")` -> 0 results.
22. `read_document(recap_document_id=502340632, chunk_index=[2,3,4,5], chunk_size=8000)` -> Nov. 20, 2026 D.R.I. Memorandum & Order ($1.3B Set-Aside, service requirements, harm-reduction provisions).
23. `search(type="o", court="ca1", case_name="Washington v. U.S. Department of Housing and Urban Development")` -> 1 result, 171 F.4th 473 (`opinion_id: 11830723`).
24. `search(type="o", court="scotus", case_name="National Institutes of Health v. American Public Health")` -> 0 results.
25. `search(type="o", court="scotus", case_name="AIDS Vaccine Advocacy Coalition")` -> 0 results.
26. `read_document(opinion_id=11830723, chunk_index=[0,1], chunk_size=8000)` -> *Washington v. HUD*, 171 F.4th 473 (1st Cir. Apr. 1, 2026) (FY2025 CoC litigation history).
27. `search(type="o", court="scotus", q='"Tucker Act" "grant" "Administrative Procedure Act"', filed_after="2025-03-01", num_results=20)` -> 2 results, *Department of Education v. California*, 604 U.S. 650 (2025) (`24A910`).
28. `search(type="o", court="scotus", case_name="Thakur")` -> 0 results.
29. `search(type="o", court="scotus", q='"American Public Health" "National Institutes of Health"', filed_after="2025-07-01", num_results=10)` -> 1 result, *Mullin v. Friends of the Ruidosa Church* (`26A560`, Nov. 9, 2026, `opinion_id: 11525671`).
30. `read_document(recap_document_id=502340632, chunk_index=[6,7,8,9], chunk_size=8000)` -> Nov. 20, 2026 D.R.I. Memorandum & Order (harm-reduction, sex/gender, local advocacy, and EO criteria).
31. `get_endpoint_item(endpoint_id="clusters", item_id=10658242, fields=["case_name", "date_filed", "sub_opinions"])` -> *NIH v. American Public Health Assn.* (`25A103`) sub-opinion IDs.
32. `read_document(recap_document_id=502340632, chunk_index=[10,11,12], chunk_size=8000)` -> Nov. 20, 2026 D.R.I. Memorandum & Order (Tier 1 threshold review and *State Farm* holdings).
33. `search(type="o", court="ca1", docket_number="26-2354")` -> 0 published opinions.
34. `read_document(opinion_id=11810153)` -> *NIH v. APHA* (`25A103`) per curiam order.
35. `read_document(opinion_id=11810154)` -> *NIH v. APHA* (`25A103`) Justice Barrett concurrence.
36. `search(type="d", court="ca1", docket_number="26-2354")` -> 1 docket, First Circuit `26-2354` (`docket_id: 75244401`).
37. `search(type="rd", court="ca1", docket_number="26-2354", num_results=25)` -> 45 First Circuit RECAP entries (25 returned, including full docket text of the Dec. 21 stay denial order by Judges Montecalvo, Aframe, and Dunlap; Dec. 21 expedited briefing order; Dec. 15 supplemental briefing order on the Further Continuing Appropriations Act, 2027; Dec. 16 supplemental briefs; Dec. 11 opposition brief; and two amicus filings).
38. `read_document(opinion_id=11525671, chunk_index=[0,1], chunk_size=8000)` -> *Mullin v. Friends of the Ruidosa Church* (`26A560`, Nov. 9, 2026, per curiam).
39. `read_document(opinion_id=11451385, chunk_index=[2,3], chunk_size=8000)` -> *DHS v. League of Women Voters* (`26A308`, Justice Jackson dissent).
40. `read_document(recap_document_id=505429076, chunk_index=[0,1,2], chunk_size=8000)` -> Plaintiffs' Dec. 16, 2026 First Circuit supplemental brief on Section 175 of the Further Continuing Appropriations Act, 2027.
41. `read_document(recap_document_id=505429075, chunk_index=[0,1,2], chunk_size=8000)` -> HUD's Dec. 16, 2026 First Circuit supplemental brief on Section 175 of the Further Continuing Appropriations Act, 2027.
42. `read_document(recap_document_id=505001850, chunk_index=[0,1,2], chunk_size=8000)` -> Plaintiffs' Dec. 11, 2026 First Circuit opposition to stay pending appeal (TOC, introduction, background).
43. `read_document(recap_document_id=505001850, chunk_index=[3,4], chunk_size=8000)` -> Plaintiffs' Dec. 11, 2026 First Circuit opposition (procedural history and balance-of-harms / merits summary).
44. `search_document(opinion_id=[12105603, 11451385, 11424433, 11430669, 11525671], query="dissenting", snippet_size=120)` -> checked dissent authorship across 5 OT2026 SG stay opinions.
45. `search_document(opinion_id=[12105603, 11451385, 11424433, 11430669, 11525671], query="concurring", snippet_size=120)` -> checked concurrence authorship across 5 OT2026 SG stay opinions.

## 3. Web Search MCP Lookups (`websearch`)

1. `web_search(query='"National Alliance to End Homelessness" "Continuum of Care" "First Circuit" December 2026', max_results=5)` -> returned Dec. 21, 2026 NAEH press release and Dec. 22 news report on the First Circuit's stay denial, plus background releases on the FY2025/FY2026 CoC litigation.
2. `web_search(query='"Supreme Court" "Sauer" OR "Trump administration" "stay" denied October OR November OR December 2026', max_results=5)` -> returned coverage of *Mullin v. National TPS Alliance* (`26A841`), *Trump v. Thakur* (`26-210`), and late-2026 emergency docket orders.
3. `web_search(query='"Trump v. Thakur" "Supreme Court" stay 2026', max_results=5)` -> confirmed *Trump v. Thakur* (`26-210`) was a cert denial on Nov. 16, 2026 rather than an OT2026 stay denial (one result snippet linked a third-party market page on *Thakur*, an unrelated case, which was not opened).
4. `web_search(query='"26A921" OR ("National Alliance to End Homelessness" "Supreme Court" December 2026)', max_results=5)` -> returned the official `supremecourt.gov` docket snippet for `26A921` (confirming only the Dec. 28, 2026 submission entry to Justice Jackson) and Public Rights Project litigation overview.
5. `web_search(query='"National Institutes of Health v. American Public Health" "2618"', max_results=5)` -> located *NIH v. American Public Health Ass'n* (`25A103`, Aug. 21, 2025) cluster ID `10658242` for CourtListener retrieval.
6. `web_search(query='"application for stay" "denied" "Justice" ("Trump" OR "Department of" OR "Secretary" OR "Noem" OR "Mullin" OR "Vought" OR "Kennedy") 2026', max_results=5)` -> returned coverage of the withdrawn Nov. 2026 TPS stay application and *Miot v. Trump*.
7. `web_search(query='"Supreme Court" ("denies" OR "denied") ("Trump administration" OR "Solicitor General" OR "emergency") stay 2026', max_results=5)` -> identified the two recent SG stay denials in *USPS v. California* (`26A305`, Sept. 14, 2026) and *Trump v. Kingdom* (`26A416`, Oct. 21, 2026).
8. `web_search(query='"climate grant" "Supreme Court" "stay" November OR December 2026', max_results=5)` -> confirmed *Zeldin v. Climate United Fund* (`26-589`) was filed as a cert petition rather than a stay application.
