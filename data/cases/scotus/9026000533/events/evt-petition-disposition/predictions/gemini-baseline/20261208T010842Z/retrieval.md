# Retrieval Log

Mode: `forward` (`decided_before: null`, `cutoff: null`, `snapshot_date: 2026-12-08`). No searches were run for this case (`26-533` / `Yew v. Davenport`); external lookups were limited to corpus priors and the recent Supreme Court precedent cited in the petition (*T.M. v. University of Maryland Medical System Corp.*).

## 1. CLI & Corpus Lookups (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000533" --event "evt-petition-disposition" --role predictor`
   - Transfer line: none (`paths` helper).
   - Result: Confirmed `case_id = scotus/9026000533`, `corpus = corpus/corpus.db`, and `event = data/cases/scotus/9026000533/events/evt-petition-disposition/event.yaml`.

2. `uv run fedcourts query --help`
   - Transfer line: none (`--help`).
   - Result: Inspected structured filter flags for `fedcourts query`.

3. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 10` (chained in shell with query #4 below)
   - Transfer line: `ranged corpus reads: 44 GET(s), 11468800 byte(s)`
   - Result: Returned 10 recent 2020s SCOTUS GVR priors (e.g., *Shante Maurice Anthony v. United States*, No. 26-5378; *Jamie Hackney v. United States*, etc.), illustrating typical represented criminal/intervening-precedent GVR profiles.

4. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 5` (chained in shell with query #3 above)
   - Transfer line: warm cache / second stderr line in combined command output (`0 GET(s), 0 byte(s)` after initial ranged warm-up).
   - Result: Returned 5 recent 2020s SCOTUS denied cert petitions for baseline comparison.

5. `uv run fedcourts query --court scotus --docket-number 25-197`
   - Transfer line: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Result: Returned corpus row `scotus/73215956` (*T. M. v. University of Maryland Medical System Corporation, et al.*, No. 25-197), confirming cert granted `2025-12-05` after 2 distributions, merits decided `2026-06-18`, and `merits_judgment: "affirmed"`.

6. `uv run fedcourts query --court scotus --originating-court ca3 --era 2020s --limit 10`
   - Transfer line: none (CLI usage error: `No such option: --originating-court`).
   - Result: Failed flag validation; re-issued immediately using supported `--court` and `--disposition` flags below.

7. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10` (chained in shell with query #8 below)
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 10 recent 2020s SCOTUS plenary cert grants, including *James P. Abrams v. United States*, No. 25-1236 (originating from CA3, `distribution_count: 3`, represented by Supreme Court counsel with multiple amici).

8. `uv run fedcourts query --court ca3 --era 2020s --limit 5` (chained in shell with query #7 above)
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 5 Third Circuit 2020s corpus rows.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="University of Maryland Medical System"`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions", " docketNumber"]`, `num_results=5`)
   - Result (`query_id: 19c561ce`, `count: 2`): Returned the December 5, 2025 cert grant order in *T. M. v. University of Maryland Medical System Corporation* (`146 S. Ct. 878`, `cluster_id: 11076866`) and the November 18, 2024 cert denial in *Faresha Sims v. University of Maryland Medical System Corporation* (`145 S. Ct. 569`, `cluster_id: 11152183`), plus a warning on the leading space in `' docketNumber'`.

2. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `citation="146 S. Ct. 1739"`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "docketNumber", "syllabus", "opinions"]`, `num_results=5`)
   - Result (`query_id: c08d30d9`, `count: 1`): S. Ct. parallel citation had not yet been indexed on the slip opinion cluster; returned an unrelated token match (*Portuondo v. Agard*, 529 U.S. 61 (2000)).

3. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q='"Rooker-Feldman"'`, `filed_after="2026-01-01"`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "docketNumber", "syllabus"]`, `num_results=5`)
   - Result (`query_id: 5a0865b4`, `count: 2`): Located the June 18, 2026 merits decision in *T. M. v. University of Md. Medical System Corporation*, No. 25-197 (`cluster_id: 10877643`, revised 6/19/26, and `cluster_id: 10876934`).

4. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10877643`, `fields=["id", "case_name", "date_filed", "sub_opinions", "syllabus", "judges"]`)
   - Result: Confirmed author Justice Sonia Sotomayor, `date_filed: "2026-06-18"`, and `opinion_id: 11345156`.

5. `mcp_courtlistener_read_document` (`opinion_id=11345156`, `chunk_index=[0, 1]`, `chunk_size=8000`)
   - Result: Read Syllabus and opening of *T. M. v. University of Maryland Medical System Corp.*, No. 25-197 (decided June 18, 2026), confirming the 5–4 affirmance of the Fourth Circuit's *Rooker-Feldman* dismissal, holding that *Rooker-Feldman* is not limited to decisions of a State's highest court, and noting Justice Thomas's concurrence and Justice Barrett's dissent (joined by Chief Justice Roberts and Justices Kagan and Gorsuch).

6. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q='"University of Maryland Medical System"'`, `filed_after="2026-06-19"`, `fields=["caseName", "dateFiled", "docketNumber", "citation"]`, `num_results=10`)
   - Result (`query_id: 87749c4a`, `count: 0`): Confirmed zero subsequent Supreme Court GVR orders or opinions citing *T.M.* after June 18, 2026.

## 3. Open-Web Lookups

- None attempted.
