# Retrieval Log

Mode: `forward` (`record/context.json` has `"mode": "forward"`, `"snapshot_date": "2026-12-05"`, `"cutoff": "2026-12-06"`, `"cut_kind": "arrival-position"`). No web searches (`google_web_search` / `web_fetch`) were run, and no outcome or external forecast of `26A800` was queried or encountered.

## 1. Corpus Queries (`uv run fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 26A785`
   - Stderr: `ranged corpus reads: 21 GET(s), 5373952 byte(s)`
   - Result: 1 row (`scotus/9526000785`, *Nidal Malik Hasan v. Colonel Andrew Sergent*, prior stay application filed `2026-12-02`, `referred_to_court: true`, `response_requested: false`, `response_filed_at: "2026-12-03"`, `amicus_briefs: 0`, `disposition: "denied"` on `2026-12-04`, `has_opinion: false`).

2. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Stderr: `ranged corpus reads: 5 GET(s), 1310720 byte(s)`
   - Result: 10 recent 2020s SCOTUS `denied` rows (including capital stay applications `26A785`, `26A753`, `26A762`, `26A776`, `26A686` and cert petitions).

3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Stderr: `ranged corpus reads: 32 GET(s), 8388608 byte(s)`
   - Result: 10 recent 2020s SCOTUS `granted` rows (including cert grants such as `25-1236` and substantive stay grants `26A596` and `26A641`).

4. `uv run fedcourts query --court scotus --citation "66 F.4th 844"`
   - Stderr: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Result: 0 rows (with CLI note that `--citation` matches a case's own parallel reporter citations rather than a citing-cases graph).

5. `uv run fedcourts query --court scotus --citation "90 F.4th 1043"`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 0 rows (same CLI note on `--citation`).

6. `uv run fedcourts query --court scotus --citation "346 U.S. 137" --limit 10`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 0 rows (same CLI note on `--citation`).

7. `uv run fedcourts query --court scotus --era 2020s --disposition granted --include-applications --limit 25`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 25 recent 2020s granted rows including extension applications and substantive grants (`26A596`, `26A641`).

8. `uv run fedcourts query --court scotus --docket-number 24-5225`
   - Stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: 1 row (`scotus/72484466`, *Nidal M. Hasan v. United States*, direct-review certiorari petition from CAAF No. `21-0193`, `distribution_count: 1`, `disposition: "denied"` on `2025-03-31`, `has_opinion: false`).

9. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 30`
   - Stderr: `ranged corpus reads: 3 GET(s), 786432 byte(s)`
   - Result: 30 recent 2020s denied SCOTUS rows, filtered locally to 10 substantive interim applications (`26A785`, `26A753`, `26A762`, `26A776`, `26A752`, `26A729`, `26A686`, `26A715`, `26A716`, `26A698`) to inspect empirical `response_requested`, `referred_to_court`, and `amicus_briefs` rates on capital vs. non-capital applications.

*(Note: `uv run fedcourts paths --court "scotus" --docket "9526000800" --event "evt-motion-disposition" --role predictor`, `uv run fedcourts query --help`, and reading `metrics/statpack.json` locally were also executed via shell.)*

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", case_name="Hasan v. Sergent", num_results=10, fields=[...])`
   - Result: `count: 0`.

2. `mcp_courtlistener_search(type="r", case_name="Hasan v. Sergent", num_results=10, fields=[...])`
   - Result: `count: 3` — Tenth Circuit No. `26-3257` (`docket_id=75336474`), Tenth Circuit No. `26-3250` (`docket_id=75247063`), and District of Kansas No. `5:26-cv-03460` (`docket_id=75170891`).

3. `mcp_courtlistener_search(type="o", citation="90 F.4th 1043", num_results=5, fields=[...])`
   - Result: `count: 1` — *Drinkert v. Payne*, 90 F.4th 1043 (10th Cir. 2024) (`cluster_id=9461008`, `opinion_id=11659691`).

4. `mcp_courtlistener_get_endpoint_schema(endpoint_id="docket-entries")`
   - Result: Endpoint schema for `docket-entries`.

5. `mcp_courtlistener_read_document(opinion_id=11659691, chunk_index=0, chunk_size=8000)`
   - Result: Error `"No text is available for this document."`

6. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=30, query={"docket": 75336474, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "id"})`
   - Result: 5 entries on `ca10` No. `26-3257` through `2026-12-05` 06:17 AM (Entry 5 `id=488010273`, order by Judges Holmes, Tymkovich, and McHugh denying motion for stay).

7. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=30, query={"docket": 75247063, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "id"})`
   - Result: 19 entries on `ca10` No. `26-3250` (including Entry 17 `id=487631530` vacating district court stay on `2026-12-02` and Entry 19 `id=488009772` recording SCOTUS denial of `26A785` on `2026-12-04`).

8. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=40, query={"docket": 75170891, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "id"})`
   - Result: 36 entries on `ksd` No. `5:26-cv-03460` (including Entry 23 `id=487295920` Nov. 30 stay order and Entry 35 `id=488008829` Dec. 5 Memorandum and Order denying habeas petition, leave to amend, and stay).

9. `mcp_courtlistener_search(type="o", q='"Burns v. Wilson" "full and fair" military habeas', num_results=5, fields=[...])`
   - Result: `count: 106` (including *Lips v. Commandant, U.S. Disciplinary Barracks*, 997 F.2d 808 (10th Cir. 1993), `opinion_id=170067`, and *Wilson v. Payne*, 731 F. Supp. 3d 1232 (D. Kan. 2024)).

10. `mcp_courtlistener_get_endpoint_schema(endpoint_id="recap-documents")`
    - Result: Endpoint schema for `recap-documents`.

11. `mcp_courtlistener_read_document(opinion_id=170067, chunk_index=0, chunk_size=8000)`
    - Result: Chunk 0 of *Lips v. Commandant*, 997 F.2d 808 (10th Cir. 1993) (setting out Tenth Circuit four-factor *Dodson*/*Burns* military habeas test).

12. `mcp_courtlistener_call_endpoint(endpoint_id="recap-documents", num_results=10, query={"docket_entry": 488010273, "fields": ["id", "document_number", "attachment_number", "description", "is_available", "page_count"]})`
    - Result: `recap_document_id=503980824` (3 pages, `is_available: true`).

13. `mcp_courtlistener_call_endpoint(endpoint_id="recap-documents", num_results=10, query={"docket_entry": 488008829, "fields": ["id", "document_number", "attachment_number", "description", "is_available", "page_count"]})`
    - Result: `recap_document_id=503979315` (3 pages, `is_available: true`).

14. `mcp_courtlistener_call_endpoint(endpoint_id="recap-documents", num_results=10, query={"docket_entry": 487631530, "fields": ["id", "document_number", "attachment_number", "description", "is_available", "page_count"]})`
    - Result: `recap_document_id=503585446` (6 pages, `is_available: true`).

15. `mcp_courtlistener_call_endpoint(endpoint_id="recap-documents", num_results=10, query={"docket_entry": 487295920, "fields": ["id", "document_number", "attachment_number", "description", "is_available", "page_count"]})`
    - Result: `recap_document_id=503236627` (23 pages, `is_available: true`).

16. `mcp_courtlistener_read_document(recap_document_id=503980824)`
    - Result: Full text (5,616 chars) of Tenth Circuit Order in No. `26-3257` (`Dec. 5, 2026`) denying stay of execution.

17. `mcp_courtlistener_read_document(recap_document_id=503979315)`
    - Result: Full text (4,687 chars) of District of Kansas Memorandum and Order (`Doc. 35`, `Dec. 5, 2026`) denying § 2241 habeas petition, motion to amend, and stay of execution.

18. `mcp_courtlistener_read_document(recap_document_id=503585446)`
    - Result: Full text (9,767 chars) of Tenth Circuit Order in No. `26-3250` (`Dec. 2, 2026`) vacating D. Kan.'s Nov. 30 stay.

19. `mcp_courtlistener_search(type="o", case_name="Santucci v. Commandant", num_results=5, fields=[...])`
    - Result: `count: 0`.

20. `mcp_courtlistener_search(type="o", court="scotus", case_name="Santucci", num_results=10, fields=[...])`
    - Result: `count: 2` (unrelated 1998 and 1983 *Santucci v. United States* entries).

21. `mcp_courtlistener_search(type="o", court="scotus", case_name="Payne v. Drinkert", num_results=10, fields=[...])`
    - Result: `count: 0`.

22. `mcp_courtlistener_search(type="o", court="scotus", q='"Drinkert" OR "Santucci v. Commandant"', num_results=10, fields=[...])`
    - Result: `count: 0`.

23. `mcp_courtlistener_search(type="o", citation="145 S. Ct. 1470", num_results=5, fields=[...])`
    - Result: `count: 4` (including *Nidal M. Hasan v. United States*, Docket `24-5225`, `cluster_id=11191050`, `2025-03-31`).

24. `mcp_courtlistener_search(type="o", citation="84 M.J. 181", num_results=5, fields=[...])`
    - Result: `count: 0`.

25. `mcp_courtlistener_search_document(recap_document_id=503236627, query="Santucci", snippet_size=400)`
    - Result: 6 matches in D. Kan. Nov. 30, 2026 stay order (`Doc. 23`).

26. `mcp_courtlistener_search_document(recap_document_id=503236627, query="October 2", snippet_size=400)`
    - Result: 6 matches in D. Kan. Nov. 30, 2026 stay order (`Doc. 23`).

27. `mcp_courtlistener_search(type="o", citation="346 U.S. 137", num_results=5, fields=[...])`
    - Result: `count: 14` (unrelated `137 S. Ct. 346` matches).

28. `mcp_courtlistener_search(type="o", citation="517 U.S. 314", num_results=5, fields=[...])`
    - Result: `count: 5` (including *Lonchar v. Thomas*, 517 U.S. 314 (1996), `cluster_id=118015`).

29. `mcp_courtlistener_call_endpoint(endpoint_id="recap-documents", num_results=5, query={"docket_entry": 488010095, "fields": ["id", "document_number", "attachment_number", "description", "is_available", "page_count"]})`
    - Result: `recap_document_id=503980636` (16 pages, `is_available: true`).

30. `mcp_courtlistener_read_document(recap_document_id=503980636, chunk_index=[0, 1, 2, 3], chunk_size=8000)`
    - Result: Full text (26,210 chars) of Respondent's Response to Emergency Motion for a Stay in Tenth Circuit No. `26-3257` (`Dec. 5, 2026` at 03:36 AM).
