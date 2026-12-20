# Retrieval Log

Mode: `forward` (`snapshot_date: 2026-12-07`, `cutoff: null`). No search or lookup sought or retrieved any post-snapshot disposition or external forecast of `Hodges v. Gloria` (No. 26-503).

## 1. Corpus Lookups (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000503" --event "evt-petition-disposition" --role predictor`
   - Returned case/corpus/event paths (`case_id: scotus/9026000503`, `event: data/cases/scotus/9026000503/events/evt-petition-disposition/event.yaml`).
2. `uv run fedcourts query --help` (inspected in chunks via `head`/`sed`/`tail`)
   - Returned CLI flag documentation.
3. `uv run fedcourts query --court scotus --citation "56 F.4th 1238" --citation "597 U.S. 507" --citation "445 U.S. 507" --limit 15`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned 0 rows, with note explaining `--citation` matches only a row's own parallel reporter citations across the 195 SCOTUS rows carrying citations.
4. `uv run fedcourts query --court scotus --era 2020s --limit 10`
   - Combined with `--help | tail -n 45`; output truncated in console after `--help` lines before JSON rows rendered.
5. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`
   - Stderr: `ranged corpus reads: 32 GET(s), 8323072 byte(s)`
   - Returned 10 recent OT2026 granted SCOTUS cert rows (e.g., *James P. Abrams v. United States*, No. 25-1236, `distribution_count: 3`), inspected for distribution-count and counsel/amici patterns.
6. `uv run fedcourts query --court scotus --judge "Consuelo M. Callahan" --judge "Lucy H. Koh" --era 2020s --limit 10`
   - Stderr: `ranged corpus reads: 747 GET(s), 195756032 byte(s)`
   - Returned 0 rows (lower-court panel judges are not populated on SCOTUS cert rows).
7. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 8`
   - Stderr: `ranged corpus reads: 2 GET(s), 524288 byte(s)`
   - Returned 8 recent OT2026 denied SCOTUS cert rows (e.g., *The GEO Group, Inc. v. Nwauzor*, No. 25-828; *Derick Irisha Brown v. United States*, No. 25-1342; *TitleMax of Virginia, Inc. v. Spicher*, No. 25-1359) for distribution-count and salience-band context.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", case_name="Lathus v. City of Huntington Beach", num_results=10, fields=["caseName", "citation", "court_id", "dateFiled", "docketNumber", "citeCount"])`
   - Returned 1 result: *Shayna Lathus v. City of Huntington Beach*, 56 F.4th 1238 (9th Cir. 2023-01-05) (No. 21-56197, `citeCount: 93`).
2. `mcp_courtlistener_search(type="o", q='"Lathus" "Huntington Beach"', num_results=10, fields=["caseName", "citation", "court_id", "dateFiled", "docketNumber"])`
   - Returned 4 Ninth Circuit opinions (*Lathus*; *Klin v. Cloudera, Inc.*, 121 F.4th 1180 (9th Cir. 2024); *Doe 1 v. Twitter, Inc.*, 148 F.4th 635 (9th Cir. 2025); *Mattioda v. Nelson*, 98 F.4th 1164 (9th Cir. 2024)); zero SCOTUS opinions.
3. `mcp_courtlistener_search(type="o", court="scotus", q='"Branti" "Pickering"', filed_after="2020-01-01", num_results=15, fields=["caseName", "citation", "dateFiled", "docketNumber", "judge"])`
   - Returned 0 results.
4. `mcp_courtlistener_search(type="o", court="scotus", q='"Lathus" OR ("advisory board" "Pickering") OR ("policymaker exception" "Pickering")', filed_after="2022-01-01", num_results=15, fields=["caseName", "citation", "dateFiled", "docketNumber", "judge"])`
   - Returned 0 results.
5. `mcp_courtlistener_search(type="o", q='"Lathus v. City of Huntington Beach"', filed_after="2023-01-06", num_results=15, fields=["caseName", "citation", "court_id", "dateFiled", "docketNumber"])`
   - Returned 3 Ninth Circuit opinions (*Klin*, *Doe 1 v. Twitter*, *Mattioda*); no sister-circuit or SCOTUS opinions.
6. `mcp_courtlistener_search(type="d", q='"Lathus" "Huntington Beach"', num_results=10, fields=["caseName", "court_id", "dateFiled", "docketNumber"])`
   - Returned 113 RECAP docket matches (top results including *Lathus v. Huntington Beach City Of*, C.D. Cal., `cacd`, filed 2021-04-29; no SCOTUS docket surfaced).
7. `mcp_courtlistener_search(type="o", court="scotus", q='"Pickering" "First Amendment"', filed_after="2022-01-01", num_results=15, fields=["caseName", "citation", "dateFiled", "docketNumber", "judge"])`
   - Returned 4 results, including *Kennedy v. Bremerton School Dist.*, 597 U.S. 507 (2022) and *Kari Macrae v. Matthew Mattos*, 145 S. Ct. 2617 (2025-06-30) (No. 24-355, Statement of Justice Thomas respecting denial of certiorari).
8. `mcp_courtlistener_search(type="o", court="scotus", case_name="Kari Macrae v. Matthew Mattos", num_results=5, fields=["caseName", "citation", "cluster_id", "dateFiled", "docketNumber", "judge", "opinions"])`
   - Returned 1 result (`opinion_id: 11811086`, snippet noting public-school teacher fired for pre-employment political expression on TikTok).
9. `mcp_courtlistener_read_document(opinion_id=11811086)`
   - Returned error `"No text is available for this document."`
10. `mcp_courtlistener_search(type="o", court="scotus", q='"respecting the denial of certiorari" OR "dissenting from the denial of certiorari" "First Amendment"', filed_after="2024-10-01", num_results=15, fields=["caseName", "citation", "dateFiled", "docketNumber", "judge"])`
    - Returned 57 matches (15 shown), including *L. M. v. Town of Middleborough*, 145 S. Ct. 1489 (2025-05-27) (Alito, J., joined by Thomas, J., dissenting from denial), *Coalition Life v. City of Carbondale*, 145 S. Ct. 537 (2025-02-24) (Thomas, J., dissenting from denial), *Villarreal v. Alaniz*, 146 S. Ct. 939 (2026-03-23) (Sotomayor, J., dissenting from denial), and *MacRae v. Mattos*, 145 S. Ct. 2617 (2025-06-30) (Thomas, J., statement respecting denial).

## 3. Open-Web Search Lookups (`websearch` MCP)

1. `mcp_websearch_web_search(query='"MacRae v. Mattos" "145 S. Ct. 2617" Thomas Pickering', max_results=5)`
   - Returned snippets of the Supreme Court's June 30, 2025 slip opinion in *MacRae v. Mattos* (`24-355_i425.pdf`), confirming Justice Thomas authored a solo Statement respecting the denial of certiorari expressing concern over lower courts' application of *Pickering*-*Garcetti* to controversial speech while agreeing that MacRae's narrow pre-employment framing did not independently warrant review.
2. `mcp_websearch_web_search(query='"Lathus v. City of Huntington Beach" certiorari Supreme Court', max_results=5)`
   - Returned the Ninth Circuit's published January 5, 2023 opinion PDF in *Lathus* and the July 27, 2026 extension-application appendix in No. 26A126 (reproducing the Ninth Circuit memorandum already provisioned in `decision-below.txt`), confirming *Lathus* itself was never granted certiorari by the Supreme Court.
3. `mcp_websearch_web_search(query='"Borzilleri v. Mosby" "Pickering" circuit split', max_results=5)`
   - Returned snippets of *Borzilleri v. Mosby*, 874 F.3d 187 (4th Cir. 2017) (citing *Rose v. Stephens*, 291 F.3d 917 (6th Cir. 2002), and *Flynn v. City of Boston*, 140 F.3d 42 (1st Cir. 1998)), confirming that even in circuits applying *Pickering* balancing after finding *Elrod*-*Branti* applicable, the balance presumptively tips in favor of the government.
