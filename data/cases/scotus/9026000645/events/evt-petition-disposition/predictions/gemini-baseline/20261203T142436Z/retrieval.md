# Retrieval Log (`scotus/9026000645` — `evt-petition-disposition`)

Mode: `forward` (`snapshot_date: 2026-12-03`). No outcome exists yet, and no external forecasts, prediction markets, or project predictions were sought or encountered.

## 1. Local CLI (`fedcourts`) Calls

1. **Path resolution and query CLI help**
   - `uv run fedcourts paths --court "scotus" --docket "9026000645" --event "evt-petition-disposition" --role predictor`
   - `uv run fedcourts query --help`
   - Returned predictor paths (`corpus/corpus.db`, `event.yaml`) and available `fedcourts query` flags.

2. **Corpus query — *Thomas v. Humboldt County* (`No. 24-1180`) prior**
   - Command: `uv run fedcourts query --court scotus --docket-number 24-1180`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned `scotus/71639364` (*Corrine Morgan Thomas, et al. v. Humboldt County, California, et al.*), showing `disposition: "denied"`, `date_cert_denied: "2025-10-14"`, `distribution_count: 3`, `cvsg_date: null`, `salience_score: 0.0948` (`salience_selected: true` under `sal-v10`), and three amicus filers (Cato Institute, Buckeye Institute, Calabresi/Lawson/Landmark Legal Foundation). Materially helped calibrate `No. 26-645`'s weaker posture (`cert_amicus_briefs: 0`, respondent waiver).

3. **Corpus query — Seventh Amendment and incorporation precedents (`Bombolis`, `Timbs`, `Jarkesy`, `McDonald`)**
   - Command: `uv run fedcourts query --court scotus --citation "241 U.S. 211" --citation "586 U.S. 146" --citation "603 U.S. 109" --citation "561 U.S. 742" --limit 10`
   - Transfer: `ranged corpus reads: 9 GET(s), 2359296 byte(s)`
   - Result: Returned corpus rows for *Timbs v. Indiana* (586 U.S. 146), *McDonald v. City of Chicago* (561 U.S. 742), and *Minneapolis & St. Louis R. Co. v. Bombolis* (241 U.S. 211).

4. **Corpus query — 2020s granted SCOTUS cert priors**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`
   - Result: Returned 10 resolved 2020s granted rows for baseline structural comparison.

5. **Attempted corpus query with unsupported `--attorney` flag (failed)**
   - Command: `uv run fedcourts query --court scotus --attorney "Sean Connelly" --attorney "Steven M. Gombos" --limit 20`
   - Transfer: none (CLI usage error: `No such option: --attorney`; subsequent chained commands in that shell line did not execute).

6. **Corpus query — Companion pending petition *Swan Energy, Inc. v. Delaware Department of Justice* (`No. 26-647`)**
   - Command: `uv run fedcourts query --court scotus --docket-number 26-647 --include-open`
   - Transfer: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Result: Returned `scotus/9026000647` (*Swan Energy, Inc., et al. v. Delaware Department of Justice, Investor Protection Unit*), docketed `2026-11-17`, counsel `Steven M. Simpson`, originating court `Supreme Court of Delaware` (`331, 2025`), `distribution_count: 0`, `salience_score: 0.013` (`sal-v10`). Materially informed both cannibalization of plenary grant odds and the `gvr` hold-and-remand pathway.

7. **Corpus queries — 2020s `denied` and `gvr` SCOTUS priors**
   - Command 1: `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`
     - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from local cache / index)
   - Command 2: `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 5`
     - Transfer: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Result: Returned 5 recent `denied` rows and 5 recent `gvr` rows for distribution/salience comparison.

---

## 2. CourtListener MCP Calls

Because `record/documents/appendix.txt` was truncated at page 97 of 496 by the 150,000-character pipeline cap (omitting `2023 CO 23`, `529 P.3d 599`, and `2021 COA 117`, `499 P.3d 1081`), I queried CourtListener MCP for the omitted lower-court opinions and *Thomas v. Humboldt County*:

1. `mcp_courtlistener_search(type="o", case_name="Center for Excellence in Higher Education", num_results=10)` — returned 1 unrelated federal district court employment opinion (*Potts v. Center for Excellence in Higher Education, Inc.*, 244 F. Supp. 3d 1138 (D. Colo. 2017)).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Thomas v. Humboldt County", num_results=10)` — 0 results (order-list statement not indexed under that case_name query).
3. `mcp_courtlistener_search(type="o", citation="529 P.3d 599", num_results=5)` — returned *Bluestein v. State Bar*, 529 P.2d 599 (Cal. 1974) (reporter mismatch on P.3d vs. P.2d).
4. `mcp_courtlistener_search(type="o", citation="499 P.3d 1081", num_results=5)` — 0 results.
5. `mcp_courtlistener_search(type="o", court="scotus", q='"Humboldt" "Bombolis"', num_results=5)` — 0 results.
6. `mcp_courtlistener_search(type="o", court="colo", q='"CollegeAmerica"', num_results=5)` — 0 results.
7. `mcp_courtlistener_search(type="o", court="coloctapp", q='"CollegeAmerica"', num_results=5)` — **1 hit**: *State ex rel. Weiser v. Center for Excellence in Higher Education*, `2021 COA 117` (`cluster_id: 5064996`, `opinion_id: 4880377`, filed Aug. 31, 2021).
8. `mcp_courtlistener_search(type="o", court="scotus", docket_number="24-1180", num_results=5)` — 0 results.
9. `mcp_courtlistener_search_document(opinion_id=4880377, query="jury", snippet_size=500)` — **30 matches** in `2021 COA 117`, locating the jury-trial analysis at `¶¶ 57–71`.
10. `mcp_courtlistener_search(type="o", court="colo", filed_after="2023-05-01", filed_before="2023-05-25", num_results=20)` — 4 Colorado Supreme Court opinions returned, not including `2023 CO 23`.
11. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2025-10-10", filed_before="2025-10-20", num_results=20)` — 1 opinion returned (*Crawford v. Mississippi*, 146 S. Ct. 33).
12. `mcp_courtlistener_search_document(opinion_id=4880377, query="Seventh", snippet_size=500)` — **0 matches**, confirming Petitioners did not argue the Seventh Amendment in `2021 COA 117`.
13. `mcp_courtlistener_read_document(opinion_id=4880377, chunk_index=7, chunk_size=8000)` — read `2021 COA 117` `¶¶ 63–71`, confirming the jury-trial appeal was litigated purely under C.R.C.P. 38.

---

## 3. Web Searches and Official Court Document Fetches (`forward` Mode)

Used solely to read the truncated `2023 CO 23` Colorado Supreme Court opinion, Justice Gorsuch's October 14, 2025 statement in *Thomas v. Humboldt County*, and the official `supremecourt.gov` docket of companion petition `No. 26-647`:

1. `google_web_search(query='"2023 CO 23" "Center for Excellence in Higher Education" "jury" "Seventh Amendment"')` — located `Colorado v. Center for Excellence in Higher Education`, 2023 CO 23, 529 P.3d 599.
2. `google_web_search(query='"Thomas v. Humboldt County" "146 S. Ct. 27" OR "Bombolis" Gorsuch statement')` — located text summary and citations for Justice Gorsuch's statement respecting denial of certiorari in `No. 24-1180`.
3. `google_web_search(query='site:law.justia.com/cases/colorado/supreme-court/2023 "Center for Excellence in Higher Education"')` — located `https://law.justia.com/cases/colorado/supreme-court/2023/21sc781.html` (`Case No. 21SC781`).
4. `google_web_search(query='site:supremecourt.gov/opinions/25pdf "24-1180"')` — checked `supremecourt.gov` slip location for `24-1180`.
5. `web_fetch` on `https://law.justia.com/cases/colorado/supreme-court/2023/21sc677.html` and `https://law.justia.com/cases/colorado/supreme-court/2023/21sc781.html` — retrieved the exact jury-trial holding of `2023 CO 23` (`¶¶ 34–56`), including verbatim `¶¶ 54–55` rejecting *Tull v. United States* as non-binding Seventh Amendment precedent under Colorado's rule-based C.R.C.P. 38 framework.
6. `web_fetch` on `https://www.law.cornell.edu/supremecourt/text/24-1180` — retrieved verbatim Justice Gorsuch's solo statement respecting denial of certiorari in *Thomas v. Humboldt County*, 146 S. Ct. 27 (Oct. 14, 2025).
7. `web_fetch` on `https://law.justia.com/cases/colorado/supreme-court/2023/21sc781.html` — verified that `"Bombolis"`, `"Fourteenth Amendment"`, `"incorporat-"`, and `"McDonald"` do not appear anywhere in `2023 CO 23` `¶¶ 35–56`.
8. `google_web_search(query='"Blue Beach Bungalows" OR "26-645" "Bombolis" site:supremecourt.gov')` — surfaced the existence of companion petition `No. 26-647` (*Swan Energy, Inc. v. Delaware Department of Justice*); no forecast or probability surfaced.
9. `web_fetch` on `https://www.supremecourt.gov/docket/docketfiles/html/public/26-647.html` — read the official U.S. Supreme Court docket for `No. 26-647` (docketed Nov. 17, 2026; Pacific Legal Foundation counsel; response due Dec. 17, 2026; not yet distributed).
10. `google_web_search(query='site:supremecourt.gov/docket "Bombolis" OR "Blue Beach Bungalows" OR "Swan Energy"')` — confirmed `No. 26-647` and its extension application `26A440` are the only other open *Bombolis* dockets on `supremecourt.gov`.
