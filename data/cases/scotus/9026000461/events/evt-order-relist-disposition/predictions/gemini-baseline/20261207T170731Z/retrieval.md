# Retrieval Log

Mode: `forward` (`DECIDED_BEFORE` unset; live pending petition relisted on `2026-12-07` for the `2026-12-11` Conference).

## 1. Corpus CLI (`uv run fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000461" --event "evt-order-relist-disposition" --role predictor` and `uv run fedcourts query --help`
   - Resolved case/event paths (`scotus/9026000461`, `evt-order-relist-disposition`) and inspected `fedcourts query` options.
2. `uv run fedcourts query --court scotus --docket-number 25A1448`
   - Stderr transfer line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned 1 row (`scotus/73541961`, *Catherine Herridge v. Yanping Chen, et al.*, substantive stay application `25A1448`, filed `2026-06-26`, decided `2026-07-02`, `disposition: "denied"`, `referred_to_court: true`, 1 amicus brief).
3. `uv run fedcourts query --court scotus --docket-number 26-461`
   - Stderr transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned the open row for this docket (`26-461`).
4. `uv run fedcourts query --court scotus --citation "408 U.S. 665" --limit 10`
   - Stderr transfer line: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned 0 rows plus coverage note explaining `--citation` matches a row's own parallel reporter cites rather than a citing-cases graph.
5. `uv run fedcourts query --court scotus --attorney "Paul D. Clement" --limit 10`
   - Failed with CLI usage error (`No such option: --attorney`).
6. `uv run fedcourts query --court scotus --disposition granted --limit 15`
   - Stderr transfer line: `ranged corpus reads: 38 GET(s), 9895936 byte(s)`
   - Returned recent OT 2026 cert grants (including `25-1236`, *James P. Abrams v. United States*, granted `2026-12-04` out of the `2026-12-04` Conference after 3 distributions), confirming active December 2026 grant-conference cadence.
7. `uv run fedcourts query --court scotus --disposition gvr --limit 5`
   - Ran in the same shell invocation immediately after `--disposition granted --limit 15` to check recent GVR patterns (output truncated after the preceding command's rows; no additional reliance placed on its rows).

## 2. CourtListener MCP Server (`courtlistener`)

1. `search(type="r", court="dcd", docket_number="1:18-cv-03074", fields=["docket_id", "caseName", "docketNumber", "dateFiled", "dateTerminated"])`
   - Returned 1 docket: `CHEN v. FEDERAL BUREAU OF INVESTIGATION`, `docket_id: 8452745`, `dateFiled: "2018-12-21"`, `dateTerminated: null`.
2. `search(type="rd", court="dcd", docket_number="1:18-cv-03074", entry_date_filed_after="2026-06-25", order_by="entry_date_filed desc", fields=["entry_number", "entry_date_filed", "short_description", "description"])`
   - Returned 63 docket-entry rows (first 20 shown, Oct. 2026 ancillary unsealing appeal `26-5363` entries).
3. `get_more_results(query_id="eab4122b", num_results=45)`
   - Returned remaining post-June 25, 2026 D.D.C. docket entries, including Judge Christopher R. Cooper's August 7, 2026 Minute Order granting in part Herridge's cross-motion to clarify/extend stay and confirming that the $800/day contempt fine remains stayed through denial of any timely certiorari petition (or completion of Supreme Court proceedings if granted), and denying plaintiff's motion to enforce/modify the contempt order (plus Freedom of the Press Foundation's subsequent intervention/unsealing motion and ancillary appeal `26-5363`).
4. `search(type="o", court="ca4", filed_after="2026-01-01", q=""lifeblood of a free press" OR "reporter's privilege"", fields=["caseName", "dateFiled", "docketNumber", "cluster_id", "snippet"])`
   - Returned 1 Fourth Circuit opinion: `In re: Application`, No. `26-4303`, `cluster_id: 11059969`, filed `2026-11-10` (cited in petitioner's Nov. 17, 2026 reply brief as `In re United States, 2026 WL 3399358`).
5. `get_endpoint_item(endpoint_id="clusters", item_id=11059969, fields=["id", "case_name", "date_filed", "judges", "sub_opinions"])`
   - Returned cluster metadata linking `opinion_id: 11527762`.
6. `read_document(opinion_id=11527762, chunk_index=[0, 1], chunk_size=8000)`
   - Read opening chunks of Judge Wilkinson's Nov. 10, 2026 published opinion for the Fourth Circuit (`In re: Application of the United States of America for an Order Pursuant to 18 U.S.C. § 2703(d)`, No. 26-4303), involving a Stored Communications Act § 2703(d) leak investigation order directed at a reporter's service provider.
7. `search_document(opinion_id=11527762, query="privilege", snippet_size=300)`
   - Returned 3 snippets discussing *Branzburg v. Hayes*, 408 U.S. 665, 707–08 (1972), confirming the opinion arose in a criminal/investigative § 2703(d) posture rather than a civil Rule 501 or civil First Amendment subpoena case (so it is neither a direct companion nor an intervening holding splitting on civil privilege).

## 3. Open-Web Search MCP Server (`websearch`)

1. `web_search(query=""Herridge v. Chen" OR "Catherine Herridge" Supreme Court 2026", max_results=5)`
   - Returned procedural docket summaries (SCOTUS Tracker, SCOTUSblog, Law360) of the June–July 2026 stay application `25A1448` (denied July 2, 2026, Justice Kavanaugh noting he would grant). No third-party forecast or probability surfaced.
2. `web_search(query=""26-461" "Herridge" OR "relist" "Herridge" 2026", max_results=5)`
   - Returned procedural docket pages (SCOTUS Monitor docket tracker, SCOTUSblog docket page for `26-461`, and `supremecourt.gov` docket search link) confirming pending petition status. No third-party forecast or probability surfaced.
