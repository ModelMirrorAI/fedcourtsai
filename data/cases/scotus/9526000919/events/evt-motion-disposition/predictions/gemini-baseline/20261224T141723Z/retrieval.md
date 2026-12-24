# Retrieval Log — `scotus/9526000919` (`evt-motion-disposition`)

## 1. Corpus CLI lookups (`fedcourts`)

1. `uv run fedcourts paths --court scotus --docket 9526000919 --event evt-motion-disposition --role predictor`
   - Returned `case_id: scotus/9526000919`, `corpus: corpus/corpus.db`, `event: data/cases/scotus/9526000919/events/evt-motion-disposition/event.yaml`.
2. `uv run fedcourts query --help`
   - Read available structured filter flags before querying priors.
3. `uv run fedcourts query --court scotus --era 2020s --limit 15`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 15 recent resolved SCOTUS priors in the `2020s` era, including recent December 2026 substantive stay applications (`26A857`, `26A859`, `26A861`, `26A886`, `26A890`, `26A891`), showing summary denials without response requests, full-Court referrals, or amicus filings on comparable pro se private civil stay applications.
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 15`
   - Transfer line: `ranged corpus reads: 44 GET(s), 11534336 byte(s)`
   - Returned 15 recent OT2026 cert grants (`26-96`, etc.) to inspect how granted rows are structured in the corpus.
5. `uv run fedcourts query --court scotus --disposition granted-in-part --era 2020s --limit 10`
   - Transfer line: `ranged corpus reads: 1114 GET(s), 292028416 byte(s)`
   - Returned 0 rows (`disposition` stores `granted`/`denied` while `interim_reading` carries `granted-in-part`).

## 2. CourtListener MCP lookups

1. `mcp_courtlistener_search` (`type="o"`, `case_name="Adams v. Adams"`, `docket_number="3D26-0921"`, `num_results=10`)
   - Returned `count: 0` because CourtListener indexes the Third DCA docket number with a four-digit year (`3D2026-0921`).
2. `mcp_courtlistener_search` (`type="o"`, `case_name="Adams"`, `court="fladistctapp"`, `filed_after="2026-08-01"`, `num_results=20`)
   - Returned `count: 8`, locating the exact decision below: *Michelle Adams v. Max Adams*, No. `3D2026-0921` (`cluster_id=10964807`, `opinion_id=11432418`, filed `2026-09-02`).
3. `mcp_courtlistener_read_document` (`opinion_id=11432418`, full read; followed by `chunk_index=1, chunk_size=8000` and `chunk_index=0, chunk_size=8000` to inspect every page and footnote in full)
   - Read the complete 9-page published opinion of Chief Judge Scales in *Michelle Adams v. Max Adams*, No. 3D26-0921 (Fla. 3d DCA Sept. 2, 2026), confirming the pre-dismissal filing of the sanctions motion, affirmance under `Fla. Stat. § 68.093(2)(c)4.`, Applicant's written response and refusal to attend the noticed April 10, 2026 hearing, and the availability of paper prefiling motions for leave of court.
4. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q=""highest court of a State in which a decision could be had" discretionary review"`, `num_results=5`)
   - Returned `count: 16`, including *Volt Info. Sciences, Inc. v. Bd. of Trustees of Leland Stanford Jr. Univ.*, 489 U.S. 468 (1989) (`cluster_id=112212`).
5. `mcp_courtlistener_search_document` (`opinion_id=112212`, `query="highest court"`)
   - Returned 3 snippets on `28 U.S.C. § 1257` review of state-court judgments.
6. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Florida Star"`, `num_results=3`)
   - Returned *The Florida Star v. B. J. F.*, 491 U.S. 524 (1989) (`cluster_id=112307`, `opinion_id=112307`).
7. `mcp_courtlistener_search_document` (`opinion_id=112307`, `query="Supreme Court of Florida"`; `query="discretionary review"`; `query="[4]"`)
   - Read Footnote 4 of *Florida Star*, 491 U.S. at 529 n.4, citing the Florida Supreme Court's certified-question opinion at `530 So. 2d 286, 287 (1988)` (`opinion_id=1679060`).
8. `mcp_courtlistener_read_document` (`opinion_id=1679060`)
   - Read *The Florida Star v. B.J.F.*, 530 So. 2d 286 (Fla. 1988) in full, verifying that the Supreme Court of Florida holds discretionary subject-matter jurisdiction under Fla. Const. art. V, § 3(b)(3) over any DCA opinion establishing a point of law within its four corners, and that litigants must exhaust that discretionary review to satisfy `28 U.S.C. § 1257(a)`.
9. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Hollingsworth v. Perry"`, `num_results=3`) and `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `citation="558 U.S. 183"`, `num_results=3`)
   - Located *Hollingsworth v. Perry*, 558 U.S. 183 (2010) (`cluster_id=1747`, `opinion_id=9413203`).
10. `mcp_courtlistener_search_document` (`opinion_id=9413203`, `query="reasonable probability"`)
    - Verified the three-part stay-pending-certiorari standard at `558 U.S. at 190`.
11. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Cooter & Gell v. Hartmarx"`, `num_results=2`)
    - Verified *Cooter & Gell v. Hartmarx Corp.*, 496 U.S. 384 (1990) (`cluster_id=112457`), holding that voluntary dismissal does not divest a trial court of collateral sanctions jurisdiction.

## 3. Web searches

None performed. The provisioned record, committed statpack, corpus priors, and CourtListener opinions answered all factual and doctrinal questions without risking exposure to third-party commentary or post-arrival docket developments.
