# Retrieval Log

Mode: `forward` (`record/context.json`, `snapshot_date: "2026-12-17"`).

## 1. Corpus CLI Lookups (`fedcourts`)

1. Path resolution and CLI help check (non-retrieval setup):
   - Command: `uv run fedcourts paths --court "scotus" --docket "9026000562" --event "evt-petition-disposition" --role predictor && uv run fedcourts query --help`
   - Result: Printed workspace paths for `scotus/9026000562` and `fedcourts query` flag usage.
2. Recent 2020s SCOTUS denials sample:
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Stderr stats: `ranged corpus reads: 9 GET(s), 2359296 byte(s)`
   - Result: Returned 10 recent OT2025/OT2026 resolved SCOTUS denials (`26A458`, `25-1360`, `26-8`, `26-19`, `26-97`, `26-110`, `26-163`, `26-170`, `26-187`, `26-256`) with distribution counts, originating courts, and counsel structures.
3. Recent 2020s SCOTUS grants sample:
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Stderr stats: `ranged corpus reads: 30 GET(s), 7864320 byte(s)`
   - Result: Returned 10 recent OT2026 SCOTUS cert grants (`26-96`, `26-109`, `26-142`, `26-452`, etc.), illustrating counseled representation, amici presence, and multi-distribution trajectories typical of granted petitions.
4. Combined 2020s SCOTUS comparison slice:
   - Command: `uv run fedcourts query --court scotus --era 2020s --limit 15` (piped to Python summary script)
   - Stderr stats: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Summarized 15 recent resolved SCOTUS rows (`26-96`, `26-109`, `26-116`, `26-142`, `26-452`, `26A458`, `25-1360`, `26-8`, `26-19`, `26-97`, `26-110`, `26-163`, `26-170`, `26-187`, `26-256`) by disposition, distribution count, originating court, and counsel count.

*(Note: local committed `metrics/statpack.json` was also inspected via Python scripts to read the exact `Supreme Court of South Carolina` originating-court row — 85 cases, 81 resolved: 77 denied [95.1%], 4 dismissed [4.9%], 0 granted — alongside `metrics/statpack.md`.)*

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `case_name="Key v. Currie"`, `num_results=5`):
   - Returned 1 match: *Key v. Currie*, 305 S.C. 115, 406 S.E.2d 356 (S.C. July 8, 1991) (`cluster_id: 1354673`, `opinion_id: 1354673`), cited by the Supreme Court of South Carolina in the May 21, 2026 order under review.
2. `mcp_courtlistener_search` (`type="o"`, `q='"pro se" "electronic filing" "equal protection" OR "due process"'`, `num_results=10`):
   - Returned 1,216 matches (top 10 shown, including state e-filing orders and *Scott v. White*, 126 F. Supp. 3d 665 (E.D. Va. 2014)).
3. `mcp_courtlistener_read_document` (`opinion_id=1354673`):
   - Returned full text (1,444 chars) of *Key v. Currie*, 305 S.C. 115, 406 S.E.2d 356 (1991), holding that the Supreme Court of South Carolina refuses to entertain matters in its original mandamus jurisdiction where they can be entertained in state trial courts absent extraordinary public-interest or emergency grounds.
4. `mcp_courtlistener_search` (`type="o"`, `court=["ca1", "ca2", "ca3", "ca4", "ca5", "ca6", "ca7", "ca8", "ca9", "ca10", "ca11", "cadc"]`, `q='"electronic filing" "pro se" "equal protection" OR "due process"'`, `num_results=10`):
   - Returned 9 matches (federal appellate decisions mentioning pro se litigants and electronic filing).
5. `mcp_courtlistener_search` (`type="o"`, `q='"CM/ECF" "pro se" "equal protection"'`, `num_results=8`):
   - Returned 63 matches (top 8 shown, including *Gillenwater v. Harris*, Civ. No. 16-cv-495 (D.D.C. Apr. 12, 2016) (`opinion_id: 3193049`), *Magnus v. U.S. Attorney General* (`opinion_id: 11131852`), and *Samodovitz v. Troutman* (`opinion_id: 11545146`)).
6. `mcp_courtlistener_read_document` (`opinion_id=3193049`):
   - Returned full text (13,138 chars) of *Gillenwater v. Harris* (D.D.C. Apr. 12, 2016), dismissing a pro se suit against the Supreme Court Clerk challenging Supreme Court filing procedures and denying pro se CM/ECF access.
7. `mcp_courtlistener_search_document` (`opinion_id=[11545146, 11131852]`, `query="electronic"`):
   - Returned 0 literal matches in either opinion.
8. `mcp_courtlistener_search` (`type="o"`, `q='"electronic filing" "pro se" "attorneys" "equal protection"'`, `num_results=10`):
   - Returned 34 matches (top 10 shown, including *Scott v. White* (`opinion_id: 7233239`), *Landrith v. Roberts*, 999 F. Supp. 2d 8 (D.D.C. 2013) (`opinion_id: 2659834`), and *Dyer v. Maryland State Board of Education*, 187 F. Supp. 3d 599 (D. Md. 2016) (`opinion_id: 7238253`)).
9. `mcp_courtlistener_search_document` (`opinion_id=[7233239, 2659834, 7238253]`, `query="electronic filing"`):
   - Returned 2 snippets in *Scott*, 5 snippets in *Landrith* (denying pro se motions for CM/ECF passwords as moot upon dismissal), and 3 snippets in *Dyer*.
10. `mcp_courtlistener_search` (`type="o"`, `q='"5(d)(3)(B)" "pro se"'`, `num_results=6`):
    - Returned 5 matches, identifying *Folse v. Hoffman*, 122 F.4th 80 (4th Cir. Nov. 20, 2024) (`opinion_id: 11554602`) and *Allen v. Atlas Box & Crating Co.*, 59 F.4th 145 (4th Cir. 2023).
11. `mcp_courtlistener_read_document` (`opinion_id=11554602`):
    - Returned full text (14,003 chars) of *Folse v. Hoffman*, 122 F.4th 80 (4th Cir. 2024), holding under Fed. R. Civ. P. 5(d)(3)(B)(i) that pro se litigants have no general entitlement to file electronically unless authorized by court order or local rule.

## 3. Web Search Lookups (`websearch` MCP)

1. `mcp_websearch_web_search` (`query='"James C. McNeil" "SAC 181" OR "26-562" "Court of Common Pleas of South Carolina"'`, `max_results=5`):
   - Returned 5 results: (1) `supremecourt.gov` Appendix PDF link for No. 26-562; (2) `supremecourt.gov` public docket HTML page for No. 26-562; (3) Charleston County Public Index entry for `2025-CP-10-05095` (*McNeil v. SAC 181 LLC*, filed 09/09/2025); (4) South Carolina C-Track link to the August 3, 2026 Common Pleas order; and (5) a one-sentence factual case description snippet on `supremecourtcasetracker.com` (not opened; contained no forecast). Confirmed no post-December 17, 2026 docket developments beyond the provisioned snapshot.
2. `mcp_websearch_web_search` (`query='"Supreme Court Rule 29.7" OR "Rule 29.7" "Supreme Court Bar" electronic filing pro se'`, `max_results=5`):
   - Returned 5 results including the Supreme Court's Rule 29.7 text and March 16, 2026 *Guidelines for the Submission of Documents to the Supreme Court's Electronic Filing System*, confirming that represented parties submit via the Supreme Court's electronic filing system while pro se filers submit paper filings only that are scanned onto the docket.
