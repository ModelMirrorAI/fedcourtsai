# Retrieval Log (`scotus/9526000762` — `evt-brief-response-disposition`)

All external and corpus lookups stayed strictly on prior resolved cases and pre-existing lower-court precedent; no query sought the Supreme Court disposition or docket state of `26A762` (or companion dockets `26A753` / `26-6246`).

## 1. Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Transfer line: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Returned 10 recent OT2026 denied SCOTUS dockets and applications (including `26A729` *Buenaventura v. Buot*, `26-6154` / `26A686` *Overton v. Florida*, and `26A716` *Dennes v. Texas*).
2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10` (chained in the same shell invocation as #1)
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)` (warm local corpus cache from query #1 in the same shell step)
   - Returned 10 recent OT2026 granted SCOTUS rows (primarily extension grants and cert/interim grants).
3. `uv run fedcourts query --court scotus --era 2020s --party "Secretary, Florida Department of Corrections" --limit 15`
   - Failed CLI option check (`No such option: --party`, exit code 1; no corpus read executed).
4. `uv run fedcourts query --court scotus --era 2020s --include-applications --decided-before 2026-11-30 --limit 25`
   - Note & transfer line: `note: replay cutoff 2026-11-30 (from --decided-before) — priors that had not resolved by then are excluded, on top of any --decided-before Term` / `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 25 resolved SCOTUS rows decided before `2026-11-30`.
5. `uv run fedcourts query --court scotus --era 2020s --disposition denied --include-applications --decided-before 2026-11-30 --limit 30`
   - Note & transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Filtered for substantive applications and capital cases; surfaced `26A729`, `26A686` (*Overton v. Florida*), `26A715`, `26A716` (*Dennes v. Texas*), and `26A698`.
6. `uv run fedcourts query --court scotus --era 2020s --disposition granted --include-applications --decided-before 2026-11-30 --limit 100`
   - Note & transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Filtered for substantive granted applications; surfaced `26A560` (*Mullin v. Friends of the Ruidosa Church*, federal applicant stay grant with `response_requested: true`, `referred_to_court: true`).
7. `uv run fedcourts query --court scotus --era 2020s --disposition denied --include-applications --decided-before 2026-11-30 --limit 100` (run three times while piping to an inline Python formatter after fixing shell quoting on the first two pipes)
   - Note & transfer line on each invocation: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Confirmed `referred_to_court: true` and `response_requested: false` on both active-warrant capital stay denials (`26A686` *Overton v. Florida* and `26A716` *Dennes v. Texas*) versus `referred_to_court: false` on non-capital chamber denials (`26A729`, `26A715`, `26A698`).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `citation="629 F.3d 1219"`, `num_results=5`)
   - Returned 1 match: *Gonzalez v. Secretary, Florida Department of Corrections*, `629 F.3d 1219` (11th Cir. Jan. 3, 2011) (`cluster_id: 182097`, `opinion_id: 182097`).
2. `mcp_courtlistener_search` (`type="o"`, `court="ca11"`, `docket_number="24-11887"`, `num_results=5`)
   - Attempted lookup of codefendant Leonardo Franqui's cited August 10, 2026 Eleventh Circuit decision (`Franqui v. Sec'y, Fla. Dep't of Corr.`, No. `24-11887`, `2026 WL 2296422`); returned `count: 0`.
3. `mcp_courtlistener_read_document` (`opinion_id=182097`, full read, and subsequently `chunk_index=[0, 1, 2]`, `chunk_size=7000`)
   - Retrieved full text (`17,914` characters) of *Gonzalez v. Secretary, Florida Department of Corrections*, 629 F.3d 1219 (11th Cir. 2011), confirming that the Eleventh Circuit expressly declined to rely on AEDPA's statute of limitations and affirmed the denial of Gonzalez's § 2254 petition on the merits (including the Confrontation Clause harmless-error claim regarding Franqui's confession and the *Rivera v. Illinois* peremptory-challenge claim).
4. `mcp_courtlistener_search` (`type="o"`, `court="ca11"`, `case_name="Franqui"`, `filed_after="2025-01-01"`, `num_results=5`)
   - Attempted broader case-name search in `ca11` for codefendant Franqui's unpublished 2026 opinion; returned `count: 0`.

## 3. Web Search

- No web searches (`google_web_search` or `web_fetch`) were attempted.
