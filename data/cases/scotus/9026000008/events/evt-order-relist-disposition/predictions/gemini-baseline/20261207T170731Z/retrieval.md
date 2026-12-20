# Retrieval Log

Mode: `forward` (`record/context.json`). Every call attempted beyond the provisioned `record/` inputs and prompt/schema/statpack files is logged below, including failed CLI invocations and empty responses.

## Local Repository Context Consulted Beyond Provisioned `record/` and `metrics/statpack.md`

- `data/schedule/term-calendar.json` — verified the OT2026 Supreme Court conference and case-distribution schedule (specifically that `LIST 3` for the `2026-12-11` Conference distributes on `2026-12-07`, four days after the `2026-12-04` Conference).

## `fedcourts` CLI Calls

1. `uv run fedcourts paths --court "scotus" --docket "9026000008" --event "evt-order-relist-disposition" --role predictor` and `uv run fedcourts query --help`
   - Result: printed resolved case/event paths and CLI flag documentation (no corpus reads).
2. `uv run fedcourts query --court scotus --citation "607 U.S. 492" --limit 5`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned (note printed that only 195 SCOTUS rows carry parallel reporter citations).
3. `uv run fedcourts query --court scotus --citation "606 U.S. 522" --limit 5`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 0 rows returned.
4. `uv run fedcourts query --court scotus --era roberts --disposition denied --limit 10`
   - Result: failed (exit code 2) with `Unknown era 'roberts'; an era is one decade token` (chained `uv run fedcourts open-events --stage cert` did not execute).
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Stderr: `ranged corpus reads: 41 GET(s), 10682368 byte(s)`
   - Result: 10 recent 2020s SCOTUS granted petitions (including No. `25-1236`, *Abrams v. United States*, granted `2026-12-04` from the `2026-12-04` Conference).
6. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 10 recent 2020s SCOTUS cert denials through `2026-12-07` (from the `2026-12-04` Conference).
7. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 10`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 10 recent 2020s SCOTUS GVRs through `2026-12-07` (including three criminal GVRs issued `2026-12-07` from the `2026-12-04` Conference and earlier OT2026 civil GVRs at `distribution_count` 2–3).
8. `uv run fedcourts query --court scotus --docket-number "26-319" --include-open`
   - Stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: 1 row (*Krystle Perry, et vir v. Stacy Marteney, et al.*, `scotus/9026000319`, Fourth Circuit Free Exercise petition cited in BIO p. 16).
9. `uv run fedcourts open-events --stage cert`
   - Result: failed (exit code 2) with `No such option: --stage`.
10. `uv run fedcourts open-events`
    - Result: failed (exit code 2) with `Missing option '--court'.`
11. `uv run fedcourts open-events --court scotus`
    - Result: failed (exit code 2) with `Name the case by exactly one of --docket and --docket-number.` (chained `25-77` lookup did not execute).
12. `uv run fedcourts query --court scotus --docket-number "25-77" --include-open`
    - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Result: 1 row (*Stephen Foote, et al. v. Ludlow School Committee, et al.*, `scotus/73272830`, showing `distribution_count: 13`, `disposition: "denied"`, `date_cert_denied: "2026-04-20"`).
13. `uv run fedcourts open-events --court scotus --docket 9026000008`
    - Result: listed the single open event on this docket (`evt-order-relist-disposition`).
14. `uv run fedcourts query --court scotus --docket-number "26-319" --include-open` (piped to Python one-liner extracting status fields)
    - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Result: confirmed `26-319` (*Perry v. Marteney*) had `distribution_count: 0` and `disposition: None`.

## CourtListener MCP Calls

1. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Mirabelli v. Bonta"`)
   - Result: 1 cluster (`cluster_id: 10802600`, *Mirabelli v. Bonta*, `146 S. Ct. 797`, No. `25A810`, filed `2026-03-02`, with snippets for per curiam opinion `11554598`, Barrett concurrence `11554599`, and Kagan dissent `11554600`).
2. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Mahmoud v. Taylor"`)
   - Result: 4 clusters including *Mahmoud v. Taylor*, `606 U.S. 522`, No. `24-297`, filed `2025-06-27` (`cluster_id: 10776817`).
3. `mcp_courtlistener_search` (`type="r"`, `court="mdd"`, `docket_number="8:24-cv-01487"`)
   - Result: 1 RECAP docket (`docket_id: 68553391`, *Polk v. Montgomery County Board of Education*, No. `8:24-cv-01487`, assigned to Judge Deborah L. Boardman, `dateTerminated: null`).
4. `mcp_courtlistener_search` (`type="o"`, `case_name="Wood v. Florida Department of Education"`)
   - Result: 4 clusters including *Katie Wood v. Florida Department of Education*, `142 F.4th 1286` (11th Cir. `2025-07-02`, `cluster_id: 10622870`).
5. `mcp_courtlistener_read_document` (`opinion_id=11554598`)
   - Result: error `"No text is available for this document."`
6. `mcp_courtlistener_read_document` (`opinion_id=11554599`)
   - Result: error `"No text is available for this document."`
7. `mcp_courtlistener_read_document` (`opinion_id=11554600`)
   - Result: error `"No text is available for this document."`
8. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `docket=68553391`, `order_by="-date_filed"`, `num_results=30`)
   - Result: returned the 30 most recent District of Maryland docket entries through Entry 53 (`2026-02-20` Paperless Order staying district-court proceedings on Plaintiff's remaining Title VII claim until Supreme Court disposition of the cert petition).
9. `mcp_courtlistener_search` (`type="o"`, `case_name="Mirabelli v. Olson"`)
   - Result: 2 S.D. Cal. clusters (`691 F. Supp. 3d 1197` (`2023-09-14`) and `820 F. Supp. 3d 1123` (`2025-12-22`)).

## `websearch` MCP Calls

1. `mcp_websearch_web_search` (`query=""Mirabelli v. Bonta" "Per Curiam" "teachers" 2026"`, `max_results=5`)
   - Result: 5 results summarizing the March 2, 2026 *Mirabelli v. Bonta* per curiam ruling on emergency application No. `25A810`.
2. `mcp_websearch_web_search` (`query=""Wood v. Florida Department of Education" certiorari OR "Supreme Court" 2025 OR 2026"`, `max_results=5`)
   - Result: 5 results summarizing *Wood v. Florida Department of Education*, 142 F.4th 1286 (11th Cir. 2025) (no SCOTUS cert grant).
3. `mcp_websearch_web_search` (`query=""Bates v. Pakseresht" "en banc" OR certiorari 2025 OR 2026"`, `max_results=5`)
   - Result: 5 results showing Ninth Circuit *sua sponte* en banc rehearing vote failed in *Bates v. Pakseresht*.
4. `mcp_websearch_web_search` (`query=""Mirabelli v. Bonta" "otherwise denied" OR "teachers" "Barrett" 2026"`, `max_results=5`)
   - Result: 5 results (Justia, SCOTUSblog, commentary) confirming exact vote breakdown in *Mirabelli v. Bonta*: granted as to parents and otherwise denied as to teachers; only Thomas and Alito would grant in full; Barrett concurred joined by Roberts and Kavanaugh; Sotomayor would deny in full; Kagan dissented joined by Jackson.
5. `mcp_websearch_web_search` (`query=""Geraghty v. Jackson Local School District" "Sixth Circuit" OR "6th Cir" 2025 OR 2026"`, `max_results=5`)
   - Result: 5 results confirming N.D. Ohio summary judgment decision (`2024 WL 3758499`), with no Sixth Circuit teacher-pronoun appellate split.
6. `mcp_websearch_web_search` (`query=""Pakseresht v. Bates" OR "Bates v. Pakseresht" "petition for a writ of certiorari" OR "Supreme Court" 2026"`, `max_results=5`)
   - Result: 5 results confirming Ninth Circuit en banc denial on February 13, 2026 and no SCOTUS cert grant.
7. `mcp_websearch_web_search` (`query=""Dolce v. Connetquot" "Second Circuit" OR certiorari 2026"`, `max_results=5`)
   - Result: 5 results confirming *Dolce v. Connetquot Central School District*, No. 25-1197 (2d Cir. Aug. 31, 2026), affirming Rule 12(b)(6) dismissal of K–12 teachers' classroom speech claims.
8. `mcp_websearch_web_search` (`query="site:law.cornell.edu/supremecourt/text/25A810 "teachers" OR "Pickering" OR "Garcetti" OR "denied""`, `max_results=5`)
   - Result: 5 LII snippets from *Mirabelli v. Bonta*, No. `25A810`, detailing the separate parent and teacher subclasses.
9. `mcp_websearch_web_search` (`query=""Mirabelli" "Ninth Circuit" "teachers" 2026"`, `max_results=5`)
   - Result: 5 results confirming the Ninth Circuit stay remained in place as to the teacher subclasses pending Ninth Circuit merits review.
10. `mcp_websearch_web_search` (`query=""25-77" "Supreme Court" "Mirabelli" OR "Ludlow" OR "GVR" 2026"`, `max_results=5`)
    - Result: 5 results showing Justice Kagan's *Mirabelli* dissent citing *Foote v. Ludlow School Committee*, No. `25-77`, and SCOTUSblog confirming *Foote* cert denied on April 20, 2026.
11. `mcp_websearch_web_search` (`query=""Foote v. Ludlow" "April 20, 2026" OR "statement" OR "dissenting" "25-77""`, `max_results=5`)
    - Result: 5 results confirming *Foote*, No. `25-77`, was denied on April 20, 2026 without a published dissent after repeated relists through April 17, 2026.
12. `mcp_websearch_web_search` (`query=""Littlejohn v. School Board" OR "Lee v. Poudre" certiorari "Supreme Court" 2025 OR 2026"`, `max_results=5`)
    - Result: 5 results confirming *Littlejohn v. School Board of Leon County*, No. `25-259`, cert denied April 27, 2026 after post-*Mirabelli* supplemental briefing, and *Lee v. Poudre School District R-1*, No. `25-89`, cert denied October 14, 2025 with a Statement respecting denial by Justice Alito, joined by Justices Thomas and Gorsuch.
13. `mcp_websearch_web_search` (`query=""Olentangy Local School District" certiorari "Supreme Court" 2026"`, `max_results=5`)
    - Result: 5 results (Ohio Supreme Court property valuation litigation; no SCOTUS cert grant in *Defending Education v. Olentangy*).
14. `mcp_websearch_web_search` (`query=""Kluge v. Brownsburg" OR "Geraghty v. Jackson Local" appeal OR "Seventh Circuit" OR "Sixth Circuit" 2025 OR 2026"`, `max_results=5`)
    - Result: 5 results showing *Kluge v. Brownsburg Community School Corp.*, No. 24-1942 (7th Cir. Aug. 5, 2025), remanding a teacher's Title VII pronoun/name religious-accommodation claim for trial under *Groff v. DeJoy*.
15. `mcp_websearch_web_search` (`query=""Mirabelli v. Bonta" OR "Mirabelli v. Olson" "Ninth Circuit" "argued" OR "argument" OR "opinion" 2026"`, `max_results=5`)
    - Result: 5 results confirming *Mirabelli* remained pending on appeal in the Ninth Circuit as of late 2026 without a final Ninth Circuit merits decision.
