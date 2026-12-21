# Retrieval Log — `scotus/73500251` (`evt-brief-judgment`, `20261221T030948Z`)

Mode: `forward` (pending OT2026 merits case; certiorari granted Oct. 1, 2026; Respondent's merits brief filed Dec. 14, 2026; oral argument scheduled Jan. 19, 2027). No forecasts, prediction markets, or commentary odds were sought or encountered.

## 1. `fedcourts` CLI & Corpus Lookups

1. `uv run fedcourts paths --court "scotus" --docket "73500251" --event "evt-brief-judgment" --role predictor`
   - Returned paths for `case_id` (`scotus/73500251`), `corpus` (`corpus/corpus.db`), and `event` (`data/cases/scotus/73500251/events/evt-brief-judgment/event.yaml`).
2. `uv run fedcourts query --help`
   - Inspected CLI query filter flags prior to querying the corpus.
3. `uv run fedcourts query --court scotus --disposition granted --merits-judgment any --limit 15`
   - Transfer stderr: `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
   - Returned 15 resolved SCOTUS granted-merits rows (e.g., *Salazar v. Paramount Global*, *Harrow*, recent OT2024–OT2025 merits dispositions and counsel metadata).
4. `uv run fedcourts query --court scotus --docket-number 25-500`
   - Transfer stderr: `ranged corpus reads: 22 GET(s), 5767168 byte(s)`
   - Returned `scotus/73278551`, *George M. Tronsrue, III v. Elsa M. Tronsrue*, No. 25-500 (from Supreme Court of Illinois, Nos. 130596, 130597): filed `2025-10-22`, distributed once (`2026-01-09`), `response_requested: null`, `disposition: "denied"` on `2026-01-12`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="nd", case_name="Marschner v. Marschner", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "absolute_url"])`
   - Returned 4 North Dakota *Marschner* decisions, identifying the decision below: *Marschner v. Marschner*, `2026 ND 66` (`cluster_id=10803887`, `opinion_id=11270617`, filed `2026-03-04`).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Howell v. Howell", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "absolute_url"])`
   - Broad search returned 295 matches; narrowed in call #6 below by 2017 filing window.
3. `mcp_courtlistener_search(type="o", court="scotus", case_name="Hunter v. United States", filed_after="2025-10-01", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "absolute_url"])`
   - Returned *Hunter v. United States*, `608 U.S. 713` (`cluster_id=10877049`, `opinion_id=11345144`, filed `2026-06-18`).
4. `mcp_courtlistener_read_document(opinion_id=11270617)` and follow-up chunked read `mcp_courtlistener_read_document(opinion_id=11270617, chunk_index=[0,1,2,3], chunk_size=7000)`
   - Retrieved the complete 25,587-character text of *Marschner v. Marschner*, `2026 ND 66` (Justice Tufte's majority opinion ¶¶ 1–16 and Chief Justice Fair McEvers's concurring opinion ¶¶ 17–23), recovering the portion omitted under `petition.txt`'s 150,000-character appendix cap.
5. `mcp_courtlistener_read_document(opinion_id=11345144, chunk_index=[0,1], chunk_size=8000)` and `mcp_courtlistener_read_document(opinion_id=11345144, chunk_index=[19,20,21,22], chunk_size=8000)`
   - Retrieved the syllabus, majority opening (Kagan, J., for an 8–1 Court), concurrences, and dissent (Thomas, J.) in *Hunter v. United States* (June 18, 2026) on enforcement of voluntary waivers.
6. `mcp_courtlistener_search(type="o", court="scotus", case_name="Howell v. Howell", filed_after="2017-01-01", filed_before="2017-12-31", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"])`
   - Located *Howell v. Howell*, `581 U.S. 214` (`cluster_id=4391294`, `opinion_id=4168364`, filed `2017-05-15`).
7. `mcp_courtlistener_search(type="o", court="scotus", case_name="Mansell v. Mansell", filed_after="1989-01-01", filed_before="1989-12-31", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"])`
   - Located *Mansell v. Mansell*, `490 U.S. 581` (`cluster_id=112267`, `opinion_id=112267`, filed `1989-05-30`).
8. `mcp_courtlistener_read_document(opinion_id=4168364)` and chunked read `mcp_courtlistener_read_document(opinion_id=4168364, chunk_index=[2,3,4], chunk_size=7000)`
   - Read *Howell v. Howell*, 581 U.S. 214 (2017) in full (Breyer, J., for 7 Justices; Thomas, J., concurring in part and concurring in the judgment).
9. `mcp_courtlistener_search(type="o", court="scotus", case_name="Soto v. United States", filed_after="2024-10-01", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"])`
   - Returned cert-order entries; refined via `"1413a"` query in call #14 below.
10. `mcp_courtlistener_read_document(opinion_id=112267)`
    - Read *Mansell v. Mansell*, 490 U.S. 581 (1989) (Marshall, J., majority; O'Connor, J., dissent), including settlement-agreement facts and footnote 5.
11. `mcp_courtlistener_search(type="o", court="scotus", case_name="Hillman v. Maretta", filed_after="2013-01-01", filed_before="2013-12-31", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"])`
    - Located *Hillman v. Maretta*, `569 U.S. 483` (`cluster_id=873660`, `opinion_id=873660`, filed `2013-06-03`).
12. `mcp_courtlistener_search(type="o", court="scotus", case_name="Ridgway v. Ridgway", filed_after="1981-01-01", filed_before="1981-12-31", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"])`
    - Located *Ridgway v. Ridgway*, `454 U.S. 46` (`cluster_id=110578`, filed `1981-11-10`).
13. `mcp_courtlistener_read_document(opinion_id=873660)` and `mcp_courtlistener_read_document(opinion_id=873660, chunk_index=[6,7,8,9,10,11], chunk_size=8000)`
    - Read *Hillman v. Maretta*, 569 U.S. 483 (2013) (Sotomayor, J., majority; Thomas, J., concurring in judgment; Alito, J., concurring in judgment).
14. `mcp_courtlistener_search(type="o", court="scotus", q=""1413a"", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"])` and `mcp_courtlistener_read_document(opinion_id=11243423, chunk_index=[0,1], chunk_size=8000)`
    - Located and read syllabus/opening of *Soto v. United States*, `605 U.S. 360` (June 12, 2025) (Thomas, J., unanimous 9–0 opinion on Combat-Related Special Compensation, 10 U.S.C. § 1413a).
15. `mcp_courtlistener_search(type="o", q=""Howell" "indemnification" "1408"", filed_after="2024-01-01", fields=["caseName", "court_id", "citation", "dateFiled", "cluster_id"])`, `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=10861451, fields=["case_name", "date_filed", "sub_opinions"])`, and `mcp_courtlistener_read_document(opinion_id=11328878)`
    - Checked recent 2024–2026 state appellate decisions citing *Howell*, § 1408, and indemnification (*Marschner*, *In re Marriage of Tronsrue*, *Remus v. Nunn*, *Zesiger*, and *Cline v. Pritchard*, `2026 MT 108`).

## 3. Web Fetches (`supremecourt.gov` Live Docket)

1. `web_fetch` on `https://www.supremecourt.gov/RSS/Cases/JSON/25-1349.json` (two calls: first extracting post-Dec. 14, 2026 `ProceedingsandOrder` and `Other` entries; second extracting exact `DocketPDF` URLs for the November/December 2026 amicus filings):
   - Confirmed live docket status through Dec. 21, 2026: case set for argument Tuesday, Jan. 19, 2027 (entry dated Nov. 25, 2026); Respondent's brief filed Dec. 14, 2026; two petitioner-side amicus briefs filed Nov. 20, 2026 (*Military Spouse JD Network*; *The American Academy of Matrimonial Lawyers*); two respondent-side amicus briefs submitted Dec. 18, 2026 (*American Retirees Association*; *VETERANHOPE.ORG*, alongside *Service Women's Action Network* listed in `Other`); and **no United States (Solicitor General) amicus brief** on file.
2. `web_fetch` on the four `supremecourt.gov/DocketPDF/25/25-1349/...` amicus PDF URLs:
   - Failed to parse the binary PDF streams and returned a confabulated summary (referencing the "2016 Frozen Benefit Rule" and misreading filename prefix `AraMarschner` as a party name). That output was immediately identified as a binary-PDF extraction failure and completely discarded; only verified quotes/citations to amici appearing inside the provisioned merits briefs and docket JSON metadata were used.
