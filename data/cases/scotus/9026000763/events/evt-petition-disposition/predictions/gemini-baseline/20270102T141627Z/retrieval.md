# Retrieval Log

## 1. Corpus CLI Lookups (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000763" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Confirmed predictor paths (`case_id: scotus/9026000763`, `corpus: corpus/corpus.db`, `event: data/cases/scotus/9026000763/events/evt-petition-disposition/event.yaml`) and reviewed structured filter flags (no ranged corpus transfer line emitted).
2. `uv run fedcourts query --court scotus --era 2020s --limit 5 && uv run fedcourts query --court scotus --citation "523 U.S. 538" --limit 5`
   - Transfer line: `ranged corpus reads: 5 GET(s), 1114112 byte(s)`
   - Returned 5 recent 2020s resolved SCOTUS rows (substantive applications/petitions with `sal-v10` metadata) and queried reporter citation `523 U.S. 538` (*Calderon v. Thompson*).
3. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5`
   - Transfer line: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
   - Returned 5 recent OT2026 granted cert petitions (e.g., `26-96`, *Department of the Interior v. Shoshone-Bannock Tribes*) for structural comparison of counsel, distribution counts, and salience signals against the current petition.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `court=["ca1".."cafc"]`, `q=""27(a)(4)" reply "before" OR "wait""`, `num_results=10`)
   - Returned `count: 0` (punctuation/parentheses in phrase query matched no indexed opinions).
2. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="dockets"`, `item_id=74654506`, `fields=["id", "case_name", "docket_number", "date_filed", "date_terminated", "panel_str"]`)
   - Confirmed CourtListener holds only stub metadata for Fifth Circuit docket No. 25-20171 (`Fornesa v. Enterprise Fin`, `date_filed: null`, `panel_str: ""`), matching `lower-court-docket.txt`.
3. `mcp_courtlistener_search` (`type="o"`, `q=""27(a)(4)" "reply""`, `num_results=10`)
   - Returned `count: 128` across all courts (primarily state appellate rules named Rule 27(a)(4), e.g., Texas and Tennessee appellate opinions).
4. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Calderon v. Thompson"`, `num_results=5`)
   - Returned `count: 11`, locating *Calderon v. Thompson*, 523 U.S. 538 (1998) (`cluster_id: 118202`, `opinion_id: 118202`).
5. `mcp_courtlistener_search_document` (`opinion_id=118202`, `query="recall its mandate"`)
   - Returned 2 matching excerpts in *Calderon v. Thompson* addressing the Ninth Circuit's recall of its mandate.
6. `mcp_courtlistener_read_document` (`opinion_id=118202`, `chunk_index=2`, `chunk_size=8000`)
   - Read pages 548–550 of *Calderon v. Thompson*, 523 U.S. 538 (1998) (the exact pages cited at Pet. 4), confirming the Court's holding that recalling a mandate is an extraordinary power of last resort exercised only in grave, unforeseen circumstances given profound interests in finality and repose.
7. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Hazel-Atlas Glass"`, `num_results=3`)
   - Returned `count: 3`, locating *Hazel-Atlas Glass Co. v. Hartford-Empire Co.*, 322 U.S. 238 (1944) (`cluster_id: 103987`, `opinion_id: 103987`).
8. `mcp_courtlistener_search_document` (`opinion_id=103987`, `query="fraud"`)
   - Returned 20 of 55 matches in *Hazel-Atlas Glass*, 322 U.S. 238 (1944), confirming that vacatur of a prior appellate mandate there rested on established proof of deliberate fraud perpetrated on the Patent Office and Third Circuit—a standard petitioners explicitly disclaim invoking here (`Pet. 4`).
9. `mcp_courtlistener_search` (`type="o"`, `court=["ca1".."cafc"]`, `q=""Fed. R. App. P. 27(a)(4)" OR "Rule 27(a)(4)""`, `num_results=10`)
   - Returned `count: 0` due to search syntax handling of parentheses.
10. `mcp_courtlistener_search` (`type="o"`, `court=["ca1".."cafc"]`, `q=""Rule 27" "reply" "7 days" "motion" "wait""`, `num_results=5`)
    - Returned `count: 0`.

## 3. Web Search Lookups (`mcp_websearch_web_search`)

All web searches queried general Federal Rules of Appellate Procedure Rule 27 text, Advisory Committee Notes, and circuit local rules on acting on motions prior to a reply; no search queried docket `26-763` or *Fornesa*, and no external forecasts surfaced:

1. `""Rule 27" "Advisory Committee Notes" "wait" "reply" "27(a)(4)""` (`max_results=3`) — Returned FRAP 27 text (`27(a)(4)`: 7-day deadline to file a reply) and 1967 Advisory Committee Notes.
2. `""Subdivision (a)(4)" "Rule 27" "reply" "wait""` (`max_results=3`) — Returned U.S. Code FRAP 27/28 notes detailing the 2002 and 2009 time-computation amendments restoring the 7-calendar-day reply deadline under Rule 27(a)(4), and contrasting Rule 27(a)(3)(A)'s notice rule for granting certain motions early.
3. `""1998" "Subdivision (a)(4)" "Rule 27" "reply" "court""` (`max_results=3`) — Returned appellate Rule 27 text excerpts.
4. `""5th Cir. R. 27" "reply" "27(a)(4)" OR "before a reply""` (`max_results=3`) — Returned a DOJ Fifth Circuit filing noting that FRAP 27(a)(4) was added in 1998 to allow replies to motion responses.
5. `""Fifth Circuit" "Rule 27" "reply to a response" OR "act on a motion before""` (`max_results=3`) — Returned Fourth Circuit Local Rule 27(d)(2) ("The Court will not ordinarily await the filing of a reply before reviewing a motion and response") alongside FRAP 27 text.
6. `"site:ca5.uscourts.gov "27(a)(4)" OR "27.4" "reply""` (`max_results=3`) — Returned the Fifth Circuit FRAP / Local Rules / I.O.P. table of contents listing Local Rules 27.1–27.5 and I.O.P. General Standards for Ruling on Motions.
7. `"site:ca5.uscourts.gov "General Standards for Ruling on Motions""` (`max_results=3`) — Returned Fifth Circuit rules table-of-contents PDF snippets.
8. `""General Standards for Ruling on Motions" "reply" "Fifth Circuit""` (`max_results=3`) — Returned Fifth Circuit practice slides and rules table-of-contents snippets.
9. `""Subdivision (a)(4)" "await" OR "without waiting" "reply" "Rule 27""` (`max_results=3`) — Returned comparative appellate Rule 27 procedural-motion rules.
10. `"site:govinfo.gov "Subdivision (a)(4)" "reply" "Rule 27""` (`max_results=3`) — Returned U.S. Code Title 28 Appendix FRAP 27 Committee Notes (2009 and 2016 amendments).
11. `"site:govinfo.gov "COMMITTEE NOTES ON RULES—1998 AMENDMENT" "Subdivision (a)(4)""` (`max_results=2`) — Returned U.S. Code FRAP/FRCP Committee Notes PDFs.
