# Retrieval Log

Mode: `forward` (`cutoff: null`, `decided_before: null`, `snapshot_date: 2026-12-11`). No lookup sought or surfaced any third-party or project forecast of `scotus/9026000601` (No. 26-601).

## 1. `fedcourts` CLI Calls

1. `uv run fedcourts paths --court "scotus" --docket "9026000601" --event "evt-petition-disposition" --role predictor`
   - Returned `case_id: scotus/9026000601`, `corpus: corpus/corpus.db`, `event: data/cases/scotus/9026000601/events/evt-petition-disposition/event.yaml` (no ranged transfer line).
2. `uv run fedcourts query --help`
   - Returned CLI flag documentation (no ranged transfer line).
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
   - Transfer: `ranged corpus reads: 34 GET(s), 8912896 byte(s)`
   - Returned 15 recent OT2025/OT2026 granted SCOTUS cert rows for prior comparison (distribution counts, salience scores, counsel, and party posture).
4. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 15`
   - Transfer: `ranged corpus reads: 12 GET(s), 3145728 byte(s)`
   - Returned 15 recent December 2026 denied SCOTUS rows for prior comparison.
5. `uv run fedcourts query --court scotus --docket-number 26A332`
   - Transfer: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Returned `scotus/9526000332` (*Vermont Information Processing, LLC v. National Labor Relations Board*, stay application denied `2026-09-16`, originating from D.C. Cir. Nos. 24-1360, 24-1375).
6. `uv run fedcourts query --court scotus --docket-number 26-637`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned `scotus/9026000637` (*Vermont Information Processing, LLC v. National Labor Relations Board*, filed `2026-11-16`, `distribution_count: 1`, distributed for the same `2027-01-08` conference).
7. `uv run fedcourts query --court scotus --citation "146 S. Ct. 2722"`
   - Transfer: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Returned 0 rows with note that parallel reporter citations are sparsely populated in the corpus `citations` column.
8. `uv run fedcourts query --court scotus --docket-number 25-627`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned `scotus/73279071` (*Macy's Inc. v. National Labor Relations Board, et al.*, filed `2025-12-02`, `distribution_count: 2`, `disposition: "denied"` on `2026-06-15`, counsel Paul D. Clement, amici Chamber of Commerce and Former U.S. Attorneys General Meese/Mukasey et al.).

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="o", q=""Gissel" "hallmark" "benefits"", num_results=10, fields=["caseName", "court", "dateFiled", "citation", "cluster_id"])`
   - Failed with HTTP 429 rate-limit response (`Expected available in 8 seconds`).
2. `mcp_courtlistener_search(type="o", q=""direct or foreseeable pecuniary harms" "Seventh Amendment"", num_results=10, fields=["caseName", "court", "dateFiled", "citation", "cluster_id"])`
   - Failed with HTTP 429 rate-limit response (`Expected available in 8 seconds`).
3. `mcp_courtlistener_search(type="o", q=""direct or foreseeable pecuniary harms" "Seventh Amendment"", num_results=10, fields=["caseName", "court", "dateFiled", "citation", "cluster_id"])` (retry)
   - Returned 13 circuit/district opinions addressing *Thryv* pecuniary harms and the Seventh Amendment, including *NLRB v. Starbucks Corp.*, 125 F.4th 78 (3d Cir. 2024); *Vermont Information Processing, Inc. v. NLRB*, 176 F.4th 690 (D.C. Cir. May 26, 2026) (`cluster_id: 10864258`); *NLRB v. Starbucks Corp.*, 159 F.4th 455 (6th Cir. 2025); *Int'l Union of Operating Engineers v. NLRB*, 155 F.4th 1023 (9th Cir. 2025); and *3484, Inc. v. NLRB*, 137 F.4th 1093 (10th Cir. 2025).
4. `mcp_courtlistener_search(type="o", q=""Gissel" "hallmark" "Skyline Distributors"", num_results=10, fields=["caseName", "court", "dateFiled", "citation", "cluster_id"])`
   - Returned 9 circuit opinions applying or distinguishing *Skyline Distributors* on *Gissel* hallmark violations (*Overnite Transp. Co. v. NLRB*, 240 F.3d 325 (4th Cir. 2001); *Scott v. Stephen Dunn & Assocs.*, 241 F.3d 652 (2d Cir. 2001); *Be-Lo Stores v. NLRB*, 126 F.3d 268 (4th Cir. 1997); *Traction Wholesale Center Co. v. NLRB*, 216 F.3d 92 (D.C. Cir. 2000)).
5. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=10864258, fields=["id", "case_name", "date_filed", "judges", "sub_opinions"])`
   - Returned cluster metadata for *Vermont Information Processing, Inc. v. NLRB* (filed `2026-05-26`, panel Judges Millett, Pan, Walker; sub-opinions `11606812`, `11606813`, `11331702`).
6. `mcp_courtlistener_search(type="o", court="scotus", q=""Thryv" OR "direct or foreseeable pecuniary harms"", num_results=10, fields=["caseName", "dateFiled", "citation", "cluster_id"])`
   - Returned 9 results (all relating to *Thryv, Inc. v. Click-To-Call Technologies, LP*, 590 U.S. 45 (2020), confirming no SCOTUS merits opinion on NLRB *Thryv* pecuniary-harm remedies).
7. `mcp_courtlistener_search_document(opinion_id=[11331702, 11606812, 11606813], query="Seventh Amendment", snippet_size=400)`
   - Returned `"No text is available for this document."` on all three sub-opinion IDs.
8. `mcp_courtlistener_search_document(opinion_id=[11331702, 11606812, 11606813], query="direct or foreseeable", snippet_size=400)`
   - Returned `"No text is available for this document."` on all three sub-opinion IDs.
9. `mcp_courtlistener_search(type="o", citation="146 S. Ct. 2722", num_results=5, fields=["caseName", "dateFiled", "docketNumber", "citation"])`
   - Returned 0 indexed opinion results for `146 S. Ct. 2722`.
10. `mcp_courtlistener_search(type="o", court="scotus", case_name="Macy's", num_results=5, fields=["caseName", "dateFiled", "docketNumber", "citation"])`
    - Returned 5 older SCOTUS order-list entries involving Macy's (2020–2024).

## 3. Open-Web Search MCP Calls (`websearch`)

1. `mcp_websearch_web_search(query=""Vermont Information Processing" "NLRB" "Seventh Amendment" OR "Thryv"", max_results=5)`
   - Returned the opinion text excerpt of *Vermont Information Processing, Inc. v. NLRB*, No. 24-1360 (D.C. Cir. May 26, 2026) (holding the D.C. Circuit lacked jurisdiction under 29 U.S.C. § 160(e) to consider an unpreserved Seventh Amendment/*Jarkesy* challenge to *Thryv* remedies) and reporting on Chief Justice Roberts's September 2026 denial of VIP's stay application (`26A332`).
2. `mcp_websearch_web_search(query=""Thryv" "direct or foreseeable pecuniary harms" Supreme Court certiorari 2026", max_results=5)`
   - Returned legal commentary summarizing the circuit split (*Starbucks* 3d Cir., *Hiran* 5th Cir., *Starbucks* 6th Cir. vs. *Macy's / Operating Engineers* 9th Cir.) and the Supreme Court's June 2026 denial of certiorari in *Macy's Inc. v. NLRB*.
3. `mcp_websearch_web_search(query=""Vermont Information Processing" "National Labor Relations Board" petition certiorari 2026", max_results=5)`
   - Returned the supremecourt.gov docket page for `No. 26-637` (*Vermont Information Processing, LLC v. NLRB*), confirming the NLRB waived its right to respond on December 2, 2026 and the petition was distributed for the January 8, 2027 Conference.
4. `mcp_websearch_web_search(query=""Thryv" NLRB overruled OR reconsidered 2026", max_results=5)`
   - Returned labor-law updates confirming *Macy's* cert denial without comment on June 15, 2026 and noting Acting NLRB General Counsel Memorandum 25-06 disavowing *Thryv* non-equity remedies while *Thryv* itself remained pending potential Board reconsideration.
5. `mcp_websearch_web_search(query=""Macy's" "National Labor Relations Board" "25-" supremecourt.gov docket", max_results=5)`
   - Returned the supremecourt.gov docket and SG extension letters for `No. 25-627` (*Macy's Inc. v. National Labor Relations Board, et al.*), enabling direct lookup of `25-627` in the local corpus.
