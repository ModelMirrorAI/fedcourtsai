# Retrieval Log

Mode: `forward` (`decided_before: null`, `cutoff: null`, `snapshot_date: 2026-12-03`). No queries were made for this case's own disposition or for any third-party forecast of this case; no web searches (`google_web_search` / `web_fetch`) were attempted.

## 1. `fedcourts` CLI Calls

1. `uv run fedcourts paths --court "scotus" --docket "9026000501" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Transfer line: none (path resolution and CLI help).
   - Returned: resolved case/event paths and `fedcourts query` options.

2. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 8`
   - Stderr transfer line: `ranged corpus reads: 4 GET(s), 1048576 byte(s)`
   - Returned: 8 recent OT2026 resolved SCOTUS cert/application denials for corpus schema and base-rate context.

3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 8`
   - Stderr transfer line: `ranged corpus reads: 4 GET(s), 1048576 byte(s)`
   - Returned: 8 recent OT2025/OT2026 SCOTUS cert grants (checking whether any pending OT2026 grant overlaps Fourth Amendment malicious prosecution, *Heien*, or prosecutorial immunity; none did).

4. `uv run fedcourts query --court scotus --citation "602 U.S. 556" --citation "574 U.S. 54" --limit 5`
   - Stderr transfer line: `ranged corpus reads: 39 GET(s), 10223616 byte(s)`
   - Returned: 0 corpus rows carrying extracted inline citations to `602 U.S. 556` (*Chiaverini*) or `574 U.S. 54` (*Heien*) on the SCOTUS docket table.

5. `uv run fedcourts query --court scotus --judge "John B. Nalbandian" --judge "John K. Bush" --judge "Richard Allen Griffin" --limit 10`
   - Stderr transfer line: `ranged corpus reads: 745 GET(s), 195297280 byte(s)`
   - Returned: 0 SCOTUS rows (panel-judge names live on lower-court rows rather than SCOTUS cert rows).

6. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 5`
   - Stderr transfer line: `ranged corpus reads: 3 GET(s), 786432 byte(s)`
   - Returned: 5 recent OT2026 GVRs (including *Casarez v. Irigoyen Farms*, No. 25-1421, and *Harrington v. Martin*, No. 25-1348, checked below to verify whether any recent GVR involved indictment-drafting prosecutorial immunity).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", q='"Heien v. North Carolina" "malicious prosecution" "probable cause"', num_results=15)` (`query_id: a1894c65`)
   - Returned 26 opinions, including *Cahaly v. LaRosa*, 796 F.3d 399 (4th Cir. 2015), *Barrera v. City of Mount Pleasant*, 12 F.4th 617 (6th Cir. 2021), *Rivera-Guadalupe v. City of Harrisburg*, 124 F.4th 295 (3d Cir. 2024), and *Henderson v. Village of New Holland* (6th Cir. Aug. 7, 2026).

2. `mcp_courtlistener_search(type="o", q='"Chiaverini" "Heien" OR "mistake of law" "malicious prosecution"', num_results=15)` (`query_id: 07fb140d`)
   - Returned 29 opinions, including *Chiaverini v. City of Napoleon*, 602 U.S. 556 (2024), *Rivera-Guadalupe*, 124 F.4th 295 (3d Cir. 2024), *Montgomery v. Cruz* (10th Cir. Jan. 6, 2026), and *Laskar v. Hurd* (11th Cir. Nov. 23, 2026).

3. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2020-01-01", q='"malicious prosecution" OR "qualified immunity" "probable cause" "dissenting from the denial" OR "statement of"', num_results=15)` (`query_id: 02ceb38c`)
   - Returned 44 SCOTUS opinions/orders, including *Thompson v. Clark*, 596 U.S. 36 (2022), *Gonzalez v. Trevino*, 602 U.S. 653 (2024), and *Villarreal v. Alaniz*, 146 S. Ct. 939 (2026) (Sotomayor, J., dissenting from denial of certiorari).

4. `mcp_courtlistener_search(type="o", court=["ca1", ..., "cadc"], q='"Heien v. North Carolina" "probable cause" "mistake of law"', num_results=15)` (`query_id: f3faa73c`)
   - Returned 0 results (multi-court list syntax on `search` yielded empty match).

5. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2015-01-01", q='"Heien v. North Carolina" OR ("Buckley v. Fitzsimmons" "indictment")', num_results=10)` (`query_id: 1a44788f`)
   - Returned 8 SCOTUS opinions citing *Heien* (e.g., *Kansas v. Glover*, 589 U.S. 376 (2020); *Utah v. Strieff*, 579 U.S. 232 (2016)), confirming SCOTUS has not granted review on extending *Heien* to Fourth Amendment malicious prosecution.

6. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2026-06-01", q='"Harrington" OR "Roybal" OR "Casarez" OR "prosecutor" OR "immunity"', num_results=15)` (`query_id: cfce1c17`)
   - Returned 19 June 2026 SCOTUS merits opinions from late OT2025; none involved § 1983 prosecutorial indictment immunity or *Heien*.

7. `mcp_courtlistener_search(type="o", court=["ca1", ..., "cadc"], q='"Heien" "probable cause" "mistake of law"', num_results=15)` (`query_id: 31233b11`) and `mcp_courtlistener_search(type="o", court=["ca7", "scotus"], q='"Randall Martin" "Harrington"', num_results=10)` (`query_id: 742bda4b`)
   - Returned 0 results (confirming array `court` filter in `search` returns empty; switched to single-court or unrestricted `search`).

8. `mcp_courtlistener_search(type="o", q='"Barrera v. City of Mount Pleasant" OR ("Barrera" "12 F.4th 617" "Heien")', num_results=10)` (`query_id: 4daf2f63`)
   - Returned 11 opinions citing *Barrera*, confirming consistent application within the Sixth Circuit and no opposing circuit decision rejecting *Barrera*.

9. `mcp_courtlistener_search(type="o", court="ca7", q='"Harrington" "Martin" "Tippecanoe"', num_results=10)` (`query_id: 19ab2561`)
   - Returned 1 opinion: *Martin v. Goldsmith*, No. 23-2277 (7th Cir. Dec. 31, 2025) (`opinion_id: 11234001`).

10. `mcp_courtlistener_read_document(opinion_id=11234001, chunk_index=0)` and `mcp_courtlistener_search_document(opinion_id=[11234001], query="absolute immunity")`
    - Confirmed *Martin v. Goldsmith* (GVR'd as *Harrington v. Martin*, No. 25-1348) concerned prosecutors disclosing *Giglio*/excessive-force allegations to third-party employers after a deputy resigned—unrelated to drafting and presenting a grand-jury indictment.

11. `mcp_courtlistener_search_document(opinion_id=[11409838, 11538300], query="Chiaverini")`
    - Checked recent 2026 CA6 (*Henderson*) and CA11 (*Laskar*) opinions for post-*Chiaverini* developments; confirmed no split bearing on *Reguli*.

12. `mcp_courtlistener_search(type="o", q='"935 F.3d 1124" OR "854 F.3d 197"', num_results=10)` (`query_id: 341a2baf`) and `mcp_courtlistener_search_document(opinion_id=[11236231, 8414604, 4908245], query="Heien")` and `mcp_courtlistener_search_document(opinion_id=[8415522], query="Heien")`
    - Read excerpts of *United States v. Romero*, 935 F.3d 1124 (10th Cir. 2019) (`opinion_id: 8415522`), *United States v. Diaz*, 854 F.3d 197 (2d Cir. 2017) (`opinion_id: 8414604`), and *Barrera*, 12 F.4th 617 (6th Cir. 2021) (`opinion_id: 4908245`). Confirmed *Romero* expressly assumed without deciding that *Heien* applies to probable cause rather than splitting with *Diaz* or *Barrera*.

13. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2026-10-01", num_results=20)` (`query_id: dd1d4611`)
    - Returned 2 OT2026 per curiam opinions (*Mullin v. Friends of the Ruidosa Church*, No. 26A560; *FCC v. Brown*, No. 26A476), confirming no intervening OT2026 decision affects § 1983 immunity or Fourth Amendment malicious prosecution.
