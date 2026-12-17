# Retrieval Log — `scotus/9026000452` / `evt-order-judgment`

Mode: `forward` (`moment: grant`, `cutoff: 2026-12-17`). No post-grant decision exists on this docket, and no external forecast or odds estimate of this case was queried or encountered.

## 1. Local Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --help`
   - Read CLI filter options before querying.
2. `uv run fedcourts query --court scotus --docket-number 25-198`
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned *Virginia Duncan v. Rob Bonta* (`scotus/73274882`), showing `distribution_count: 23`, `disposition: null` as of `2026-12-13` (held California LCM petition).
3. `uv run fedcourts query --court scotus --docket-number 25-153`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned *Gator's Custom Guns, Inc. v. Washington* (`distribution_count: 23`, `disposition: null` as of `2026-12-13`, held Washington LCM petition).
4. `uv run fedcourts query --court scotus --docket-number 25-421`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned *National Association for Gun Rights v. Ned Lamont* (Connecticut assault weapons and LCM petition).
5. `uv run fedcourts query --court scotus --docket-number 25-238`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned *Viramontes / Khaya v. Cook County* (granted June 30, 2026 on semiautomatic assault rifles).
6. `uv run fedcourts query --court scotus --docket-number 25-566`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned *Grant v. Higgins* (granted June 30, 2026 and consolidated with `25-238` on semiautomatic rifles).
7. `uv run fedcourts query --court scotus --docket-number 24-1234` and `uv run fedcourts query --court scotus --docket-number 24-1046`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)` (and cached second lookup)
   - Returned *United States v. Ali Danial Hemani* (`scotus/72350770`, OT2025 Second Amendment merits decision) and *Wolford v. Lopez* (`24-1046`, OT2025 Second Amendment merits decision).
8. `uv run fedcourts query --court scotus --citation "597 U.S. 1" --limit 5`
   - `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned 0 rows with CLI note explaining `citations` holds a case's own parallel reporter cites rather than cited authorities.
9. `uv run fedcourts query --court scotus --disposition granted --limit 3`
   - `ranged corpus reads: 4 GET(s), 1048576 byte(s)`
   - Returned the other petitions granted on `2026-12-16` (`26-96`, `26-109`, `26-142`), confirming `Duncan v. Bonta` (`25-198`) and `Gator's Custom Guns` (`25-153`) were not granted alongside `26-452`.

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="o", court="ca3", case_name="Association of New Jersey Rifle", filed_after="2026-07-01")`
   - Returned 1 result: *Association of New Jersey Rifle and Pistol Clubs I v. Attorney General New Jersey*, No. 24-2415 (3d Cir. July 17, 2026) (`cluster_id: 11044314`, `opinion_id: 11400454`).
2. `mcp_courtlistener_search(type="o", court="scotus", q=""Second Amendment"", filed_after="2026-01-01")`
   - Returned 4 results, including *Wolford v. Lopez*, `146 S. Ct. 2032` (June 25, 2026, 6–3 opinion by Alito; Barrett concurring; Kagan dissenting; Jackson joined by Sotomayor dissenting) and *United States v. Hemani*, No. 24-1234 (June 18, 2026, `opinion_id: 11344434`).
3. `mcp_courtlistener_read_document(opinion_id=11344434, chunk_index=0, chunk_size=5000)`
   - Returned `"No text is available for this document"` on the slip-opinion stub for *Hemani*.
4. `mcp_courtlistener_search_document(opinion_id=11400454, query="CHUNG, Circuit Judge", snippet_size=500)`
   - Located Judge Chung's opinion concurring in part and dissenting in part at char offset `231686`.
5. `mcp_courtlistener_search_document(opinion_id=11400454, query="accoutrement", snippet_size=500)`
   - Located the Third Circuit majority's and Judge Shwartz's discussions of whether LCMs are "Arms" or "accoutrements."
6. `mcp_courtlistener_read_document(opinion_id=11400454, chunk_index=[18, 26, 27, 28, 29, 30, 31, 43, 44], chunk_size=8000)`
   - Read the Third Circuit en banc majority's LCM step-one/step-two analysis, Judge Smith's dissent arguing to hold c.a.v. pending *Viramontes/Grant*, Judge Chung's partial dissent, and Judge Shwartz's LCM dissent.
7. `mcp_courtlistener_search(type="o", court="scotus", citation="146 S. Ct. 1677")`
   - Returned 2 unrelated results (citation query token-matched older S. Ct. volumes).
8. `mcp_courtlistener_search(type="o", court="scotus", q="Hemani")`
   - Returned 7 results confirming *United States v. Hemani* (`cluster_id: 10876933`, June 18, 2026) and prior denial/grant orders.
9. `mcp_courtlistener_search(type="oa", court="scotus", argued_after="2026-11-01")`
   - Returned 15 oral arguments, including *Viramontes v. Cook County*, No. 25-238, argued `2026-12-02` (`audio id: 107882`).
10. `mcp_courtlistener_read_document(opinion_id=11400454, chunk_index=[19, 32, 33, 44, 45, 51, 52], chunk_size=8000)`
    - Read the conclusion of the Third Circuit majority opinion and additional sections of Judges Chung, Shwartz, and Krause's separate opinions.
11. `mcp_courtlistener_get_endpoint_schema(endpoint_id="audio")`
    - Checked valid fields (`stt_status`, `stt_transcript`) on the CourtListener `audio` endpoint.
12. `mcp_courtlistener_get_endpoint_item(endpoint_id="audio", item_id=107882, fields=["id", "case_name", "stt_status", "stt_source", "duration"])`
    - Confirmed speech-to-text transcript available (`stt_status: 1`, `duration: 4839`s) for *Viramontes v. Cook County*.
13. `mcp_courtlistener_get_endpoint_item(endpoint_id="audio", item_id=107882, fields=["id", "stt_transcript"])`
    - Read the December 2, 2026 Supreme Court oral argument transcript in *Viramontes / Khaya v. Cook County* and *Grant v. Higgins* (including exchanges on magazine capacity limits, common use, and lesser regulations).
14. `mcp_courtlistener_read_document(opinion_id=11400454, chunk_index=[34, 35, 36], chunk_size=8000)`
    - Read Judge Chung's analysis of "common wear" and *Salerno*/*NetChoice* facial-challenge limits.
15. `mcp_courtlistener_read_document(opinion_id=11400454, chunk_index=[38, 39, 53, 54, 55], chunk_size=8000)`
    - Read Judge Chung's scope discussion and Judge Krause's dissent on LCMs.
16. `mcp_courtlistener_read_document(opinion_id=11400454, chunk_index=[20, 21], chunk_size=8000)`
    - Read Judge Matey's concurrence (joined by Judge Mascott).
17. `mcp_courtlistener_search(type="o", citation="670 F.3d 1244")`
    - Located *Heller v. District of Columbia* (*Heller II*), `670 F.3d 1244` (D.C. Cir. 2011), including Judge Kavanaugh's dissent (`opinion_id: 9484844`).
18. `mcp_courtlistener_search_document(opinion_id=9484844, query="magazine", snippet_size=700)`
    - Read footnote 2 and footnote 20 (`670 F.3d at 1296 n.20`) of then-Judge Kavanaugh's *Heller II* dissent addressing >10-round magazine prohibitions.

## 3. Open-Web Searches (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search(query=""26-452" "Davenport" "Question 2" Supreme Court", max_results=5)`
   - Returned pre-grant docket trackers and the Supreme Court BIO PDF (`26-452`).
2. `mcp_websearch_web_search(query=""Viramontes v. Cook County" oral argument Supreme Court 2026", max_results=5)`
   - Confirmed *Viramontes / Khaya v. Cook County* (`25-238`) and *Grant v. Higgins* (`25-566`) were argued on December 2, 2026.
3. `mcp_websearch_web_search(query=""Duncan v. Bonta" "25-198" December 2026 Supreme Court", max_results=5)`
   - Returned docket tracker and March 2026 supplemental brief response confirming *Duncan v. Bonta* remained pending as a held cert petition.
4. `mcp_websearch_web_search(query=""SCOTUSblog" "Viramontes" OR "Khaya" "Cook County" December 2026 argument", max_results=5)`
   - Returned factual summaries of the Justices' questioning at the December 2, 2026 *Khaya v. Cook County* argument (including Solicitor General Sauer's participation and Justice Barrett's questioning).
5. `mcp_websearch_web_search(query=""United States v. Hemani" "Gorsuch" dissent concur 2026 -site:llmodds.com", max_results=4)`
   - Returned SCOTUSblog's *Hemani* page confirming the June 18, 2026 9–0 affirmance authored by Justice Gorsuch, with concurrences by Thomas, Jackson (joined by Sotomayor), and Alito (concurring in judgment, joined by Kagan).
6. `mcp_websearch_web_search(query=""Davenport" "26-452" "December 16, 2026" OR "Dec. 16, 2026" Supreme Court -site:llmodds.com -site:polymarket.com -site:kalshi.com", max_results=4)`
   - Returned pre-grant case-tracker pages (no same-day December 16 press articles indexed yet).
