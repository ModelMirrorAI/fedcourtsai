# Retrieval Log

All lookups attempted beyond the provisioned files in `data/cases/scotus/9026000637/` and the committed `metrics/statpack.md` / `metrics/statpack.json` / `metrics/docket.md`:

## 1. `fedcourts` CLI & Corpus Lookups

1. **Path resolution**
   - Command: `uv run fedcourts paths --court "scotus" --docket "9026000637" --event "evt-petition-disposition" --role predictor`
   - Corpus transfer: none (`paths` prints no transfer line).
   - Result: Confirmed `case_id scotus/9026000637`, `corpus corpus/corpus.db`, and `event.yaml` path (with `DECIDED_BEFORE` unset in forward mode).

2. **Initial party-flag attempt (CLI usage error)**
   - Command: `uv run fedcourts query --court scotus --party "National Labor Relations Board" --era 2020s --limit 30`
   - Corpus transfer: none (exited with code 2 before querying).
   - Result: Failed with `No such option: --party`; printed `fedcourts query` flag help showing `--docket-number`, `--disposition`, `--era`, etc.

3. **Initial `open-events` attempt with `--limit` (CLI usage error)**
   - Command: `uv run fedcourts open-events --court scotus --limit 50`
   - Corpus transfer: none (exited with code 2).
   - Result: Failed with `No such option: --limit`.

4. **Prior emergency stay application in this litigation (`26A332`)**
   - Command: `uv run fedcourts query --court scotus --docket-number 26A332 --include-applications`
   - Corpus transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned 1 row (`scotus/9526000332`, *Vermont Information Processing, LLC v. National Labor Relations Board*, filed `2026-09-11`, decided `2026-09-16`, `disposition: "denied"`, `amicus_briefs: 0`, `response_requested: false`, `referred_to_court: false`, `has_opinion: false`).

5. **Prior *Thryv* certiorari petition (`25-627`, *Macy's Inc. v. NLRB*)**
   - Command: `uv run fedcourts query --court scotus --docket-number 25-627`
   - Corpus transfer: `ranged corpus reads: 20 GET(s), 5242880 byte(s)`
   - Result: Returned 1 row (`scotus/73279071`, *Macy's Inc. v. National Labor Relations Board*, CA9 `23-188`, filed `2025-11-24`, decided `2026-06-15`, `disposition: "denied"`, `distribution_count: 2`, `has_opinion: false`).

6. **Prior *Thryv* / § 10(e) certiorari petition (`25-1192`, *PG Publishing Co. v. NLRB*)**
   - Command (first run in compound shell call with #4 and #5, then re-verified standalone from warm cache): `uv run fedcourts query --court scotus --docket-number 25-1192`
   - Corpus transfer: standalone warm-cache read printed `ranged corpus reads: 0 GET(s), 0 byte(s)` (initial read ran in the compound shell command after `25-627`).
   - Result: Returned 1 row (`scotus/73281674`, *PG Publishing Company, Inc., dba Pittsburgh Post-Gazette v. National Labor Relations Board, et al.*, CA3 `24-2788, 24-3057`, filed `2026-04-17`, distributed `2026-09-28`, decided `2026-10-05`, `disposition: "denied"`, `distribution_count: 1`, `has_opinion: false`).

7. **Recent 2020s SCOTUS cert grants sweep**
   - Command: `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 40`
   - Corpus transfer: `ranged corpus reads: 65 GET(s), 17039360 byte(s)`
   - Result: Returned 40 granted SCOTUS petitions (sorted newest first through `2026-12-04`); confirmed that no NLRB, *Thryv*, or NLRA § 10(e) petition has been granted on the OT2026 merits docket.

8. **Broad `open-events` attempt without docket selector**
   - Command: `uv run fedcourts open-events --court scotus`
   - Corpus transfer: none.
   - Result: Printed `Name the case by exactly one of --docket and --docket-number.`

## 2. CourtListener MCP Lookups

1. **D.C. Circuit opinion below**
   - Tool: `mcp_courtlistener_search` (`type="o"`, `case_name="Vermont Information Processing v. NLRB"`, `fields=["caseName", "dateFiled", "citation", "court_id", "docketNumber", "judge"]`, `num_results=5`)
   - Result: Returned 1 result (`query_id="5abd9f9e"`): *Vermont Information Processing, Inc. v. NLRB*, `176 F.4th 690` (D.C. Cir. May 26, 2026), No. `24-1360`, panel `Millett, Pan, Walker`.

2. **Recent appellate decisions on *Thryv* and NLRA § 10(e) (`160(e)`)**
   - Tool: `mcp_courtlistener_search` (`type="o"`, `q=""Thryv" "160(e)" OR "pecuniary harms" NLRB"`, `filed_after="2025-01-01"`, `fields=["caseName", "dateFiled", "citation", "court_id", "docketNumber"]`, `num_results=10`)
   - Result: Returned 23 matches (`query_id="acf803f4"`, top 10 shown), including *NLRB v. Allservice Plumbing*, 138 F.4th 889 (5th Cir. 2025); *Harvard Maintenance v. NLRB*, 165 F.4th 886 (5th Cir. 2026); *Vermont Information Processing, Inc. v. NLRB*, 176 F.4th 690 (D.C. Cir. 2026); *Trader Joe's Co. v. NLRB*, 167 F.4th 766 (5th Cir. 2026); *Hiran Management v. NLRB*, 157 F.4th 719 (5th Cir. 2025); *NLRB v. Starbucks Corp.*, 159 F.4th 455 (6th Cir. 2025); *Apple v. NLRB*, 143 F.4th 291 (5th Cir. 2025); *NLRB v. Macy's Inc.*, 127 F.4th 58 (9th Cir. 2025); *Preferred Building Services, Inc. v. NLRB* (D.C. Cir. Aug. 21, 2026); and *Oncor Electric Delivery Co. v. NLRB*, 174 F.4th 161 (D.C. Cir. 2026).

## 3. Web Searches (`mcp_websearch_web_search`)

1. **Background on *Macy's, Inc. v. NLRB* (No. 25-627) certiorari denial**
   - Tool: `mcp_websearch_web_search` (`query=""Macy's" "Thryv" Supreme Court certiorari 2026 NLRB"`, `max_results=5`)
   - Result: Returned 5 results (including *Macy's* May 2026 cert reply PDF and June 2026 labor-law reports) confirming that on June 15, 2026 the Supreme Court denied *Macy's* cert petition without comment despite the 3–1 circuit split (CA3/CA5/CA6 vs. CA9), and noting the government's opposition pointing to potential NLRB administrative reconsideration of *Thryv*.

2. **Status of *Thryv, Inc.* at the NLRB in 2026**
   - Tool: `mcp_websearch_web_search` (`query=""NLRB" "Thryv" overruled OR overturns OR reconsider 2026"`, `max_results=5`)
   - Result: Returned 5 results confirming that Acting NLRB General Counsel Memorandum 25-06 disavowed *Thryv* non-equitable pecuniary remedies and instructed Regional Directors not to seek them, while a two-member Board in early/mid-2026 continued applying *Thryv* pro forma solely for lack of the traditional three-member majority required to overturn Board precedent.

3. **Background on *PG Publishing Co. v. NLRB* (No. 25-1192) certiorari denial**
   - Tool: `mcp_websearch_web_search` (`query=""PG Publishing" "25-1192" Supreme Court NLRB Thryv 2026"`, `max_results=5`)
   - Result: Returned 5 results (including the federal respondent's Brief in Opposition in No. 25-1192 and the NLRB's October 2026 FRAP 28(j) letter in *Trader Joe's*) confirming that *PG Publishing* specifically challenged the Third Circuit's application of 29 U.S.C. § 160(e) to bar an employer's *Thryv* challenge where the employer had objected only generally to *Thryv* before the Board, and that the Supreme Court denied certiorari on October 5, 2026 without comment.
