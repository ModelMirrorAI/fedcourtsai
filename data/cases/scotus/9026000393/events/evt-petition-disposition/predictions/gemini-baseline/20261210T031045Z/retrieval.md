# Retrieval Log

## Local Corpus CLI (`fedcourts`)
1. `uv run fedcourts paths --court "scotus" --docket "9026000393" --event "evt-petition-disposition" --role predictor`
   - Resolved local paths (`case_id scotus/9026000393`, `corpus corpus/corpus.db`, `event data/cases/scotus/9026000393/events/evt-petition-disposition/event.yaml`); no ranged corpus reads.
2. `uv run fedcourts corpus search --query "Carruthers" --limit 10`
   - Failed (exit code 2): `No such command 'corpus'`. No corpus reads.
3. `uv run fedcourts query --help && uv run fedcourts qp-corpus --help`
   - Printed CLI help for `fedcourts query` and `fedcourts qp-corpus`; no corpus reads.
4. `uv run fedcourts query --court scotus --citation "596 U.S. 36" --citation "602 U.S. 556" --limit 5`
   - `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned 0 rows (`note: citations filter: only 195 row(s) in scope (scotus) carry any reporter citation at all...`).
5. `uv run fedcourts query --court scotus --era modern --limit 5`
   - Failed (exit code 2): `Unknown era 'modern'`, listing decade tokens (`1780s`–`2020s`). No corpus reads.
6. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5`
   - `ranged corpus reads: 36 GET(s), 9437184 byte(s)`
   - Returned 5 recent OT2026 granted rows (`scotus/73272488` *Abrams v. United States*, `scotus/73280982` *Robinhood Markets, Inc. v. Sodha*, `scotus/9026000239` *Mullin v. RAICES*, `scotus/9526000560` *Mullin v. Friends of the Ruidosa Church*, and `scotus/73520108` *Goldman Sachs Bank USA v. Brown*) showing typical relist/amicus patterns on recent grants.

## CourtListener MCP Server
1. `mcp_courtlistener_search(type="o", case_name="Carruthers v. Colton", fields=["caseName", "court", "dateFiled", "citation", "docketNumber", "cluster_id", "opinions"])`
   - Returned 1 result: *Carruthers v. Colton*, 153 F.4th 169 (2d Cir. Aug. 20, 2025), `cluster_id=10657266`, `opinion_id=11816358`.
2. `mcp_courtlistener_search(type="o", q=""Chiaverini" "favorable termination" plea", order_by="dateFiled desc", num_results=15, fields=["caseName", "court", "dateFiled", "citation", "docketNumber"])`
   - Returned 5 results: *Brill v. Ulster County* (2d Cir. Nov. 10, 2026, No. 25-2432); *Davis v. Warren*, 173 F.4th 566 (5th Cir. Apr. 21, 2026, No. 24-40599, the decision below); *Perkins v. Solomon*, 821 F. Supp. 3d 395 (E.D.N.Y. Feb. 25, 2026); *Carruthers v. Colton*, 153 F.4th 169 (2d Cir. Aug. 20, 2025); and *Gervin v. Florence*, 139 F.4th 1236 (11th Cir. June 9, 2025).
3. `mcp_courtlistener_search(type="o", case_name="Gervin v. Florence", fields=["caseName", "court", "dateFiled", "citation", "opinions"])`
   - Returned 2 results for *Deshawn Gervin v. Pamela Florence*, 139 F.4th 1236 (11th Cir. June 9, 2025) (`opinion_id=11864670`, `11864672`).
4. `mcp_courtlistener_search(type="o", case_name="Brill v. Ulster County", fields=["caseName", "court", "dateFiled", "citation", "opinions"])`
   - Returned 2 results: N.D.N.Y. (`799 F. Supp. 3d 73`, `opinion_id=11550586`) and 2d Cir. (Nov. 10, 2026, `opinion_id=11526575`).
5. `mcp_courtlistener_search_document(opinion_id=[11864670, 11526575, 11816358], query="favorable termination")`
   - Returned `"No text is available for this document."` for all 3 opinion IDs.
6. `mcp_courtlistener_search_document(opinion_id=[11864670, 11526575, 11816358], query="plea")`
   - Returned `"No text is available for this document."` for all 3 opinion IDs.
7. `mcp_courtlistener_search(type="o", citation="602 U.S. 556", fields=["caseName", "dateFiled", "citation", "judge", "opinions"])`
   - Returned 7 results including *Chiaverini v. City of Napoleon*, 602 U.S. 556 (2024) (`opinion_id=11066663`).
8. `mcp_courtlistener_search(type="o", citation="596 U.S. 36", fields=["caseName", "dateFiled", "citation", "judge", "opinions"])`
   - Returned 21 results including *Thompson v. Clark*, 596 U.S. 36 (2022) (`opinion_id=12034244`, dissent `12034245` confirming Justice Alito dissented, joined by Justices Thomas and Gorsuch).
9. `mcp_courtlistener_search_document(opinion_id=11066663, query="dissenting")`
   - Returned 14 snippets from *Chiaverini v. City of Napoleon*, 602 U.S. 556 (2024), confirming the 6–3 lineup (Kagan, J., joined by Roberts, C.J., and Sotomayor, Kavanaugh, Barrett, and Jackson, JJ.; dissents by Thomas, J., joined by Alito, J., and by Gorsuch, J.).

## Open-Web Search MCP Server (`websearch`)
1. `mcp_websearch_web_search(query=""Carruthers v. Colton" certiorari OR "Supreme Court"", max_results=5)`
   - Returned FindLaw summary of *Carruthers v. Colton* (2d Cir. 2025) and unrelated *Carruthers v. Tennessee* filings; confirmed no Supreme Court grant of certiorari in *Carruthers v. Colton*.
2. `mcp_websearch_web_search(query=""Davis v. Pullum" OR "26-393" "Supreme Court" OR SCOTUSblog", max_results=5)`
   - Returned supremecourt.gov docket listing for No. 26-393 (*Daryl L. Davis v. Deborah Pullum, et al.*, docketed Sept. 22, 2026) and unrelated pages; no external commentary or forecasts surfaced.
3. `mcp_websearch_web_search(query=""Gervin v. Florence" "favorable termination" OR "Chiaverini"", max_results=5)`
   - Returned CourtListener oral argument and FindLaw summary showing *Gervin* addressed probation-revocation arrest claims rather than plea-bargained charge dismissals.
4. `mcp_websearch_web_search(query=""Brill v. Ulster County" "favorable termination" OR "Carruthers"", max_results=5)`
   - Returned CaseMine and Justia summaries showing *Brill v. Ulster County* (2d Cir. Nov. 10, 2026) addressed unconditional New York adjournments in contemplation of dismissal (ACODs) under *Thompson*, not plea bargains.
5. `mcp_websearch_web_search(query=""Carruthers v. Colton" "favorable termination" "plea" circuit", max_results=5)`
   - Returned CaseMine summary of *Carruthers v. Colton*, 153 F.4th 169 (2d Cir. 2025), confirming the Second Circuit's holding that a charge dismissed as part of a negotiated plea agreement is not a favorable termination and reaffirming that no post-*Chiaverini* circuit split exists on QP1.
