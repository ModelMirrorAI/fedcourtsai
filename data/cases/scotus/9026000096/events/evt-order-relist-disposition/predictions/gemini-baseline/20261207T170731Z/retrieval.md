# Retrieval Log

All external and corpus lookups attempted beyond the provisioned inputs under `data/cases/scotus/9026000096/record/` and `metrics/statpack.{md,json}`:

## 1. Corpus CLI (`uv run fedcourts ...`)

1. `uv run fedcourts corpus schema`
   - Result: CLI usage error (`No such command 'corpus'`, exit code 2); ran `uv run fedcourts --help` and `--help` on `query`, `stats`, and `segment-anchors` to confirm subcommand flags.
2. `uv run fedcourts stats --court scotus --cert-stage --resolved-only --group-by salience_band` and `uv run fedcourts stats --court scotus --cert-stage --resolved-only --group-by relist_bucket`
   - Result: Both returned `"skipped": true` (`_No corpus present — run after fedcourts corpus-pull._`), as expected in a cell using remote/service corpus queries rather than a local `corpus.db` file; used `metrics/statpack.{md,json}` and `segment-anchors` for aggregate base rates.
3. `uv run fedcourts query --court scotus --docket-number 26-109`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned companion docket row `scotus/9026000109` (*J.R. Simplot Company, LLC v. Shoshone-Bannock Tribes of the Fort Hall Reservation, et al.*, `distribution_count: 2`, distributed for `2026-12-11`, five amicus counsel blocks).
4. `uv run fedcourts query --court scotus --docket-number 26-96`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (warm service cache)
   - Result: Returned open corpus metadata row `scotus/9026000096` matching the provisioned 2026-12-07 snapshot.
5. `uv run fedcourts segment-anchors --term 2026`
   - Result: Computed pooled `sal-v10` segment base rates from `metrics/statpack.json` over the 9 prior Terms `OT2017–OT2025` (`federal` risk-set and terminal rate `73.11%`, `n=212`).
6. `uv run fedcourts query --court scotus --era 2020s --limit 40`
   - Transfer: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Result: Returned 40 recent OT2026 resolved cert petitions (predominantly recent Dec. 2026 denials).
7. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 50`
   - Transfer: `ranged corpus reads: 52 GET(s), 13565952 byte(s)`
   - Result: Returned 50 recent 2020s granted cert petitions, including four OT2026 Solicitor General cert petitions granted at `distribution_count = 2` (`26-239`, `26-204`, `25-1103`, `25-1343`).
8. `uv run fedcourts query --court scotus --attorney "D. John Sauer" --limit 100`
   - Result: CLI usage error (`No such option: --attorney`, exit code 2).
9. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 40`
   - Transfer: `ranged corpus reads: 30 GET(s), 7798784 byte(s)`
   - Result: Returned 40 recent 2020s GVR cert petitions (including No. `26-48`, *Mullin v. National TPS Alliance*).
10. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 100`
    - Transfer: `ranged corpus reads: 2 GET(s), 524288 byte(s)`
    - Result: Returned 100 recent denied cert petitions (0 SG-as-petitioner rows in that window).
11. Python batch filter running `uv run fedcourts query --court scotus --era 2020s --disposition <disp> --limit 200` across `granted`, `gvr`, `denied`, and `dismissed` (4 calls)
    - Transfer: Stderr lines were captured inside Python `subprocess.run(..., capture_output=True)` rather than echoed to stdout (warm-cache / incremental ranged reads over the same 2020s disposition slices).
    - Result: Summarized SG-as-petitioner outcomes stratified by `distribution_count >= 2` vs `< 2` across the top 200 rows of each disposition (`granted`: 36 SG rows [21 with `dist >= 2`]; `gvr`: 1 SG row in top 200; `denied`: 1 SG row in top 200 [`26-210`, `dist = 1`]; `dismissed`: 0 SG rows in top 200).
12. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 1000`
    - Result: Validation error from corpus service (`Input should be less than or equal to 500`).
13. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 500`
    - Transfer: `ranged corpus reads: 36 GET(s), 9371648 byte(s)`
    - Result: Returned 500 denied cert petitions spanning `2026-11-05` to `2026-12-07`; confirmed the only SG-as-petitioner denial in that window was No. `26-210` (*Trump v. Thakur*), denied at `distribution_count = 1` without a relist.

## 2. CourtListener MCP (`courtlistener`)

1. `search(type="o", court="ca9", case_name="Shoshone-Bannock Tribes", fields=["caseName", "dateFiled", "citation", "docketNumber", "judge", "cluster_id", "opinions"])`
   - Result: 19 matches, including the Ninth Circuit panel decision (`153 F.4th 748`, `cluster_id: 10658688`, filed `2025-08-22`, Friedland majority, Bumatay dissent) and the order denying rehearing en banc (`173 F.4th 1012`, `cluster_id: 10846227`, filed `2026-04-21`, listing opinions `11855301` [Collins dissent], `11855302` [Tung dissent joined by Callahan, Bennett, R. Nelson, Bumatay, and VanDyke], and `11855303`).
2. `read_document(opinion_id=11855301)`, `read_document(opinion_id=11855303)`, and `read_document(opinion_id=11855302, chunk_index=0, chunk_size=12000)`
   - Result: All three returned `{"error": "No text is available for this document."}` on CourtListener; relied on the provisioned `petition.txt` Appendix B and `decision-below.txt` instead.
3. `search(type="o", court="scotus", case_name="Exxon Mobil", filed_after="2026-01-01", fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "opinions"])`
   - Result: 1 match — *Exxon Mobil Corp. v. Corporación Cimex, S.A. (Cuba)*, `146 S. Ct. 1909`, No. `24-699` (`cluster_id: 10878536`, decided `2026-06-23`, Kavanaugh majority, Kagan dissent joined by Sotomayor and Jackson), verifying the comprehensive-statute precedent cited in the SG's briefing.

## 3. WebSearch MCP (`websearch`)

1. `web_search(query=""Shoshone-Bannock" Simplot NDAA 2026 OR 2027 "Blackrock"", max_results=8)`
   - Result: 8 snippets, including Dec. 3, 2026 *Idaho Capital Sun*, *East Idaho News*, and *Idaho State Journal* articles reporting Shoshone-Bannock tribal opposition to Senate FY 2027 NDAA language (`S. 4784`, p. 914 / § 1091(b)) that would reaffirm and ratify BLM land patent No. `11-2021-0002`.
2. `web_search(query=""26-96" "Shoshone-Bannock" Supreme Court", max_results=8)`
   - Result: 8 snippets (Supreme Court Case Tracker factual docket overview, DOJ OSG petition PDF, and regional news coverage of the dispute).
3. `web_search(query=""FY 2027" OR "Fiscal Year 2027" "National Defense Authorization Act" compromise OR conference December 2026", max_results=8)`
   - Result: 8 snippets confirming `H.R. 8800` passed the House on July 22, 2026 (216–212), `S. 4784` failed cloture 50–46 in July 2026, and FY 2027 NDAA conference/compromise negotiations remain pending in the December 2026 lame-duck session. (A general legislative market snippet on whether the FY 2027 NDAA bill as a whole will become law this year appeared; no forecast of this Supreme Court case appeared.)
4. `web_search(query=""11-2021-0002" OR "Blackrock Land Exchange" NDAA December 2026", max_results=8)`
   - Result: 8 snippets, including a Nov. 2026 NGO coalition letter opposing the Blackrock Land Exchange NDAA rider and EPA/BLM background records.
5. `web_search(query=""National Defense Authorization Act" Wicker Rogers compromise text "2026" "FY27" OR "FY 2027" December", max_results=8)`
   - Result: 8 snippets confirming no final FY 2027 NDAA compromise bill text had been released or enacted.
6. `web_search(query=""page 914" "11-2021-0002" NDAA Simplot", max_results=8)`
   - Result: 8 snippets of background Simplot litigation and environmental records.
7. `web_search(query=""National Defense Authorization Act" "December 6, 2026" OR "December 7, 2026" OR "December 5, 2026"", max_results=8)`
   - Result: 8 snippets confirming no FY 2027 NDAA passage or final conference report release over December 5–7, 2026.
8. `web_search(query=""Idaho Capital Sun" "Simplot" "page 914"", max_results=8)`
   - Result: 8 snippets confirming the Dec. 3, 2026 *Idaho Capital Sun* report that `S. 4784` (sponsored by Sen. Wicker, p. 914 ratifying patent No. `11-2021-0002`) had been introduced in the Senate and had not advanced.
9. `web_search(query=""compromise" NDAA Wicker Reed Rogers Smith December 2026", max_results=8)`
   - Result: 8 snippets confirming no Wicker-Reed-Rogers-Smith FY 2027 NDAA compromise release as of Dec. 7, 2026.
10. `web_search(query=""26-109" "Simplot" "Shoshone-Bannock" petition certiorari", max_results=6)`
    - Result: 6 snippets (joint BIO PDF for Nos. 26-96 & 26-109, `supremecourt.gov` docket snippet for `26-96` showing `Vide 26-109`, Turtle Talk and Mountain States Legal Foundation summaries of Simplot's companion petition No. 26-109).
11. `web_search(query=""Shoshone-Bannock" "relist" OR "Relist Watch" OR "December 7, 2026" Supreme Court", max_results=6)`
    - Result: 6 snippets (older unrelated SCOTUSblog Relist Watch columns and Oct./Nov. 2026 factual case summaries; no commentary or external forecast on the Dec. 7, 2026 relist).
