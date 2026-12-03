# Retrieval Log

## 1. Local `fedcourts` CLI Lookups

1. **Path resolution and query CLI help (read-only metadata, no corpus reads):**
   - Command: `uv run fedcourts paths --court "scotus" --docket "9026000500" --event "evt-petition-disposition" --role predictor && uv run fedcourts query --help`
   - Result: Confirmed `case_id` (`scotus/9026000500`), event path, and `fedcourts query` flags.
   - Follow-up help filter: `uv run fedcourts query --help | grep -E -- '--[a-z-]+'` (listed available CLI filter flags).

2. **Segment base-rate verification against committed `metrics/statpack.json` (no corpus reads):**
   - Command: `uv run fedcourts segment-anchors --term 2026 --salience-version sal-v10`
   - Result: Verified OT2017–OT2025 (9-Term) pooled segment rates under `sal-v10`: `baseline` `risk_set` = `5.18%` (`0.05178402273444901`, `n=12668`, matching `context.json`'s `cert_anchor.rate`) and `baseline` `terminal` = `1.47%` (`0.014710015928042724`, `n=10673`).

3. **Corpus query — 2020s SCOTUS priors filtered on parallel citations (`524 U.S. 742`, `526 U.S. 629`, `38 F.4th 404`, `750 F.3d 413`):**
   - Command: `uv run fedcourts query --court scotus --era 2020s --citation "524 U.S. 742" --citation "526 U.S. 629" --citation "38 F.4th 404" --citation "750 F.3d 413" --limit 10`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned (CLI noted that `--citation` matches a case's own parallel citations across 195 populated SCOTUS rows rather than a citing-cases graph).

4. **Corpus query — 2020s SCOTUS priors filtered on `605 U.S. 303` (`Ames`):**
   - Command: `uv run fedcourts query --court scotus --era 2020s --citation "605 U.S. 303" --limit 10`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 0 rows returned (same parallel-citation column scope).

5. **Corpus query — recent resolved 2020s SCOTUS cert priors:**
   - Command: `uv run fedcourts query --court scotus --era 2020s --limit 10`
   - Stderr: `ranged corpus reads: 4 GET(s), 1048576 byte(s)`
   - Result: Returned 10 recent resolved SCOTUS priors from late 2026 (including `scotus/9026006246`, *Ricardo Gonzalez v. Florida, et al.*, denied `2026-12-01`, and routine late-2026 denials), confirming corpus recency and schema conventions.

6. **Corpus query — 2020s SCOTUS priors filtered on `--judge "Pamela Harris"`:**
   - Command: `uv run fedcourts query --court scotus --era 2020s --judge "Pamela Harris" --limit 10`
   - Stderr: `ranged corpus reads: 745 GET(s), 195297280 byte(s)`
   - Result: 0 rows returned (SCOTUS rows do not populate lower-court panel judges in the `judges` field).

## 2. CourtListener MCP Lookups

1. **Appellate treatment of *Webster v. Chesterfield County School Board*, 38 F.4th 404 (4th Cir. 2022):**
   - Tool: `mcp_courtlistener_search`
   - Parameters: `type="o"`, `q=""Webster v. Chesterfield" "Title VII""`, `num_results=15`, `fields=["caseName", "court", "dateFiled", "citation", "citeCount", "absolute_url"]`
   - Result: `count: 5` (`query_id: 52af94df`) — the E.D. Va. opinion (`534 F. Supp. 3d 537`, 2021-04-20), the Fourth Circuit's own opinion (`38 F.4th 404`, 2022-06-28), and three subsequent Fourth Circuit opinions (*Wannamaker-Amos v. Purem Novi, Inc.*, `126 F.4th 244`, 2025-01-13; *Cosby v. South Carolina Probation*, `93 F.4th 707`, 2024-02-27; *Lashley v. Spartanburg Methodist College*, `66 F.4th 168`, 2023-04-18). Confirmed zero out-of-circuit conflicts or splits over *Webster*.

2. **Recent federal appellate decisions on student-on-teacher Title VII hostile-work-environment notice (2018+):**
   - Tool: `mcp_courtlistener_search`
   - Parameters: `type="o"`, `court=["scotus","ca1","ca2","ca3","ca4","ca5","ca6","ca7","ca8","ca9","ca10","ca11","cadc"]`, `filed_after="2018-01-01"`, `q=""Title VII" "hostile work environment" student teacher ("knew or should have known" OR notice)"`, `num_results=15`, `fields=["caseName", "court", "dateFiled", "citation", "citeCount", "absolute_url"]`
   - Result: `count: 2` (`query_id: 34cb8fe8`) — *Brien Hill v. Associates for Renewal in Education*, `897 F.3d 232` (D.C. Cir. 2018-07-27), and *Roe v. Wilson*, `365 F. Supp. 3d 71` (2019-02-04). Confirmed no recent appellate split over employer notice of student harassment under Title VII.

## 3. Web Searches

None attempted.
