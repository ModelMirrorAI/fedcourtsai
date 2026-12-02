# Retrieval Log

All lookups below targeted strictly prior historical cases (`--decided-before 2026-12-01`) or long-final precedent (2005 and 2011 opinions). No web searches were run, and no lookup queried the pending Supreme Court docket (`26A762` / `9526000762`) or companion warrant dockets (`26A753` / `26-6246`).

## Corpus CLI Lookups (`fedcourts query`)

1. `uv run fedcourts query --court scotus --era 2020s --disposition denied --include-applications --decided-before 2026-12-01 --limit 20`
   - Stderr: `ranged corpus reads: 11 GET(s), 2883584 byte(s)`
   - Result: 20 recent resolved denied SCOTUS rows before `2026-12-01` (extensions plus substantive applications, including `26A686` *Overton v. Florida* and `26A716` *Dennes v. Texas*).
2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --include-applications --decided-before 2026-12-01 --limit 20`
   - Stderr: `ranged corpus reads: 25 GET(s), 6553600 byte(s)` (part of combined shell output; re-run cleanly in #4 below after output truncation).
   - Result: 20 recent resolved granted SCOTUS rows before `2026-12-01` (primarily extension grants when `--include-applications` was passed).
3. Attempted shell pipeline: `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026-12-01 --limit 100 | uv run python -c ...`
   - Failed before consumption (`Exit Code: 1`, Python `SyntaxError` in downstream inline filter before reading stdin). Re-issued cleanly below.
4. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026-12-01 --limit 100`
   - Stderr: `ranged corpus reads: 14 GET(s), 3670016 byte(s)`
   - Result: 100 denied SCOTUS rows (cert petitions + 5 substantive applications, including capital applications `26A686` and `26A716`).
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2026-12-01 --limit 100`
   - Stderr: `ranged corpus reads: 66 GET(s), 17301504 byte(s)`
   - Result: 100 granted SCOTUS rows (cert grants + 25 substantive application grants, including state-warden capital stay vacaturs `26A428` *Nelsen v. Pike* and `25A1235` *Guerrero*).
6. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026-12-01 --limit 300`
   - Stderr: `ranged corpus reads: 25 GET(s), 6553600 byte(s)`
   - Result: 300 denied SCOTUS rows containing 10 denied substantive applications (3 capital: `26A686` *Overton v. Florida*, `26A716` *Dennes v. Texas*, `26A661` *Pavatt v. Oklahoma* — all 3 with `referred_to_court: true`, `response_requested: false`, `amicus_briefs: 0`).

## CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", citation="629 F.3d 1219", num_results=3, fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id", "opinions"])`
   - Returned 1 match: *Gonzalez v. Secretary, Florida Department of Corrections*, 629 F.3d 1219 (11th Cir. Jan. 3, 2011) (`cluster_id=182097`, `opinion_id=182097`).
2. `mcp_courtlistener_search(type="o", citation="545 U.S. 524", num_results=3, fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id", "opinions"])`
   - Returned 3 matches including *Gonzalez v. Crosby*, 545 U.S. 524 (2005) (`cluster_id=799985`, lead opinion `opinion_id=9500020`).
3. `mcp_courtlistener_read_document(opinion_id=182097, chunk_index=0, chunk_size=8000)`
   - Read opening chunk of *Gonzalez v. Secretary, Florida Department of Corrections*, 629 F.3d 1219, 1220–21 (11th Cir. 2011), confirming the Eleventh Circuit bypassed the § 2244(d)(2) timeliness issue and affirmed the denial of Gonzalez's § 2254 petition on the merits.
4. `mcp_courtlistener_search_document(opinion_id=9500020, query="omissions", snippet_size=400)`
   - Retrieved footnote 5 of *Gonzalez v. Crosby*, 545 U.S. at 532 n.5, confirming that an attack based on habeas counsel's omissions ordinarily asks for a second merits determination rather than challenging the integrity of the federal habeas proceedings.
