# Retrieval Log

All lookups attempted beyond the provisioned inputs in `data/cases/scotus/9026000199/record/` and committed `metrics/statpack.md` / `metrics/statpack.json`:

## 1. Corpus CLI (`fedcourts`)

1. `uv run fedcourts corpus tables`
   - Result: Failed with CLI usage error (exit code 2: `No such command 'corpus'`), prior to checking `uv run fedcourts --help` and `uv run fedcourts query --help`.
2. `uv run fedcourts query --court scotus --docket-number 24-433 && uv run fedcourts query --court scotus --docket-number 24-361 && uv run fedcourts query --court scotus --docket-number 24-420 && uv run fedcourts query --court scotus --docket-number 23-402`
   - Stderr transfer lines: `ranged corpus reads: 21 GET(s), 5505024 byte(s)` (on `24-433`, followed by cached/ranged lookups on `24-361`, `24-420`, and `23-402`).
   - Result: Returned corpus records for the prior HISA SCOTUS petitions (`24-433`, `24-361`, `24-420` — all GVR'd on `2025-06-30`; `23-402` — cert denied on `2024-06-24`).
3. `uv run fedcourts query --court scotus --docket-number 25-1325 && uv run fedcourts query --court scotus --docket-number 24-465 && uv run fedcourts query --court scotus --docket-number 24-489`
   - Stderr transfer lines: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (on `25-1325`, plus lookups on `24-465` and `24-489`).
   - Result: Returned *Oklahoma v. United States*, No. `25-1325` (from CA6 `22-5487`, distributed for Conference of `2026-12-11`, `disposition: null` as of `2026-12-11`) and prior 2024 cross-petitions (`24-465`, `24-489`).
4. `uv run fedcourts query --court scotus --docket-number 26-430`
   - Stderr transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned *National Horsemen's Benevolent and Protective Association, et al. v. Horseracing Integrity and Safety Authority, Incorporated, et al.*, No. `26-430` (from CA5 `23-10520`, distributed for Conference of `2026-12-11`, `disposition: null` as of `2026-12-11`).
5. `uv run fedcourts query --court scotus --disposition granted --limit 100`
   - Stderr transfer line: `ranged corpus reads: 87 GET(s), 22609920 byte(s)`
   - Result: Returned 100 recent granted SCOTUS dockets (35 with populated `merits_judgment`: 21 `reversed`, 7 `vacated`, 7 `affirmed`; CA5 subset: 3 `reversed`, 2 `vacated`, 1 `affirmed`).

## 2. CourtListener MCP Server (`courtlistener`)

1. `search(type="o", citation="606 U.S. 656", fields=["caseName","citation","dateFiled","judge","cluster_id","opinions","absolute_url"])`
   - Result: Returned 3 results, identifying *FCC v. Consumers' Research*, 606 U.S. 656 (decided `2025-06-27`, `cluster_id=10776820`, `opinion_id=11243407`).
2. `search(type="o", citation="163 F.4th 294", fields=["caseName","citation","dateFiled","judge","cluster_id","opinions","absolute_url"])`
   - Result: Returned 1 result: *State of Oklahoma v. United States*, 163 F.4th 294 (6th Cir. `2025-12-17`, `cluster_id=10760271`, `opinion_id=11821430`).
3. `search(type="o", court="ca8", case_name="Walmsley v. Federal Trade Commission", fields=["caseName","citation","dateFiled","judge","cluster_id","opinions","absolute_url"])`
   - Result: Returned 0 results.
4. `read_document(opinion_id=11243407, chunk_index=[0, 1], chunk_size=8000)`
   - Result: Returned opening syllabus chunks of *FCC v. Consumers' Research*, 606 U.S. 656 (2025).
5. `search_document(opinion_id=11243407, query="private", snippet_size=400)`
   - Result: Returned 20 of 33 matching snippets in *FCC v. Consumers' Research* covering the private-nondelegation analysis.
6. `read_document(opinion_id=11821430, chunk_index=[0, 1, 2, 3], chunk_size=8000)`
   - Result: HTTP 429 rate-limit error (`Rate limit exceeded: 25/min. Expected available in 9 seconds.`).
7. `search(type="o", court="ca8", q="Walmsley Horseracing", fields=["caseName","citation","dateFiled","judge","cluster_id"])`
   - Result: HTTP 429 rate-limit error (`Rate limit exceeded: 25/min. Expected available in 9 seconds.`).
8. `read_document(opinion_id=11243407, chunk_index=[2, 3, 14, 15], chunk_size=8000)`
   - Result: Returned end of syllabus (confirming 6–3 vote lineup: Kagan majority joined by Roberts, Sotomayor, Kavanaugh, Barrett, Jackson; Kavanaugh and Jackson concurrences; Gorsuch dissent joined by Thomas and Alito) and Part III private-nondelegation opinion text.
9. `read_document(opinion_id=11821430, chunk_index=[0, 1, 2, 3], chunk_size=8000)` (retry after rate-limit window)
   - Result: Returned `"No text is available for this document."`
10. `read_document(opinion_id=11243407, chunk_index=[16, 20, 21, 22, 33, 34], chunk_size=8000)`
    - Result: Returned Kavanaugh concurrence (flagging *Humphrey's Executor* independent-agency delegations), Jackson concurrence (questioning private-nondelegation doctrine), and conclusion of Gorsuch dissent.
11. `search_document(opinion_id=11243407, query="Administrator", snippet_size=300)`
    - Result: Returned 20 of 53 matches, confirming Justice Gorsuch's dissent focused on Part II public/taxing nondelegation rather than Part III private nondelegation.
12. `search(type="o", court="scotus", case_name="Trump v. Slaughter", fields=["caseName","citation","dateFiled","judge","cluster_id","opinions"])`
    - Result: Returned 1 result: *Trump v. Slaughter*, 146 S. Ct. 2283 (decided `2026-06-29`, `cluster_id=10881681`; lead opinion `11547531` by Chief Justice Roberts; concurrence `11547532` by Justice Thomas; dissent `11547533` by Justice Sotomayor joined by Justices Kagan and Jackson).
13. `search_document(opinion_id=[11547531, 11547532], query="private", snippet_size=300)`
    - Result: Returned `"No text is available for this document."` for both opinion IDs.

## 3. Web Search MCP Server (`websearch`)

1. `web_search(query=""Oklahoma v. United States" "163 F.4th 294" Horseracing", max_results=5)`
   - Result: Returned 5 snippets summarizing *Oklahoma II*, 163 F.4th 294 (6th Cir. 2025), and district-court citations noting pending cert petition No. `25-1325`.
2. `web_search(query=""Walmsley" "Federal Trade Commission" "Eighth Circuit" Horseracing 2025 OR 2026", max_results=5)`
   - Result: Returned 5 snippets on *Walmsley v. FTC* (No. `24-420` June 30, 2025 GVR; CA8 docket `23-2687`) and cross-petition No. `26-430`.
3. `web_search(query=""25-1325" "Oklahoma" OR "Hanover Shoe" Supreme Court 2026", max_results=5)`
   - Result: Returned 5 snippets from Supreme Court docket filings in *Oklahoma v. United States*, No. `25-1325` (cert reply filed Sept. 15, 2026).
4. `web_search(query=""Walmsley" "23-2687" Eighth Circuit 2025 OR 2026", max_results=5)`
   - Result: Returned 5 snippets confirming CA8 docket `23-2687` status (last filing noted June 17, 2026; no new published post-remand opinion surfaced).
5. `web_search(query=""26-201" "Horseracing Integrity and Safety Act" "Whether"", max_results=5)`
   - Result: Returned 5 snippets confirming the FTC's consolidated petition in No. `26-201` presented the same facial private-nondelegation enforcement question.
6. `web_search(query=""Philip Serpe" "Federal Trade Commission" Horseracing 2026", max_results=5)`
   - Result: Returned 5 snippets describing *In re Philip Serpe* (FTC stay order Feb. 2026 and June 30, 2026 final FTC order upholding suspension while vacating the ALJ's $25,000 fine).
7. `web_search(query=""26-199" "26-201" "Petition GRANTED" "December 11, 2026" OR "12/11/2026"", max_results=5)`
   - Result: Returned 5 snippets of the consolidated cert-stage filings in Nos. `26-199` and `26-201` (no post-grant commentary yet published on Dec. 11, 2026).
