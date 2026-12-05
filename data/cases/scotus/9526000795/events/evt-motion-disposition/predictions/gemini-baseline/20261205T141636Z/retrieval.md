# Retrieval Log — `scotus/9526000795` (`evt-motion-disposition`)

Mode: `forward` (`snapshot_date: 2026-12-02`, `cutoff: 2026-12-02`). Per the prompt contract, no lookup was attempted for Application `26A795`'s own post-snapshot docket, disposition, or subsequent history.

## 1. Local / Ranged Corpus CLI Calls (`uv run fedcourts ...`)

1. Path resolution and CLI help inspection (non-retrieval setup):
   - `uv run fedcourts paths --court "scotus" --docket "9526000795" --event "evt-motion-disposition" --role predictor`
   - `uv run fedcourts query --help`

2. Companion and prior Supreme Court dockets cited in `application.txt` (executed in one chained shell command):
   - `uv run fedcourts query --court scotus --docket-number 26-480`
     - Stderr transfer line: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
     - Returned: `scotus/9026000480` (*Judy A. Brannberg v. John A. Cimino, et al.*), filed `2026-10-09`, `distributed_for_conference: 2026-12-04`, `distribution_count: 1`, `disposition: null`, `salience_score: 0.013`.
   - `uv run fedcourts query --court scotus --docket-number 25-27`
     - Returned: `scotus/73272708` (*Judy A. Brannberg v. Jefferson County Public Schools, et al.*), filed `2025-07-09`, `distribution_count: 1`, `disposition: denied` (`2025-10-06`). (Chained in same shell output; individual stderr transfer line fell inside the tool's collapsed middle segment.)
   - `uv run fedcourts query --court scotus --docket-number 23-1292`
     - Returned: `scotus/72479602` (*Judy A. Brannberg v. Colorado Civil Rights Division, et al.*), filed `2024-06-11`, `distribution_count: 1`, `disposition: denied` (`2024-10-07`). (Chained in same shell output.)
   - `uv run fedcourts query --court scotus --docket-number 22-1106`
     - Returned: `scotus/72475287` (*Judy A. Brannberg, et al. v. Colorado State Board of Education, et al.*), filed `2023-05-12`, `distribution_count: 1`, `disposition: denied` (`2023-10-02`). (Chained in same shell output.)

3. Recent `2020s`-era SCOTUS granted and denied priors (executed in one chained shell command):
   - `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
     - Stderr transfer line: `ranged corpus reads: 41 GET(s), 10616832 byte(s)`
     - Returned 10 recent OT2026 grants, including substantive interim applications `26A560` (*Mullin v. Friends of the Ruidosa Church*), `26A512` (*Scanlan v. Coalition for Open Democracy*), and `26A476` (*FCC v. Brown*), showing response requests / full-Court referrals / amicus participation on granted government applications.
   - `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
     - Returned 10 recent OT2026 denials, including private pro se non-capital stay applications `26A752` (*Armstrong v. Alter Trading Corp.*, filed `2026-11-25`, denied `2026-11-30`, `response_requested: false`, `referred_to_court: false`, `amicus_briefs: 0`) and `26A729` (*Buenaventura v. Buot*, filed `2026-11-20`, denied `2026-11-23`, `response_requested: false`, `referred_to_court: false`, `amicus_briefs: 0`). (Chained in same shell output.)

## 2. CourtListener MCP Calls

None attempted.

## 3. Web Searches / Fetches

None attempted.
