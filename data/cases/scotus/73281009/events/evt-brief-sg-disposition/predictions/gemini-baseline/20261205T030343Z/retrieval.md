# Retrieval Log — `scotus/73281009` (`evt-brief-sg-disposition`, `20261205T030343Z`)

Cell mode: `forward` (`DECIDED_BEFORE` unset). Total external/corpus calls remained well within the ~25-call advisory budget.

## 1. Corpus Queries (`uv run fedcourts query`)

1. **SCOTUS parallel-citation probe (`Anderson`, `Burdick`, `Crawford`)**
   - Command: `uv run fedcourts query --court scotus --citation "460 U.S. 780" --citation "504 U.S. 428" --citation "553 U.S. 181" --limit 25`
   - Footprint: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Surfaced: 0 matching rows (confirmed CLI note that `--citation` matches a row's own parallel cites rather than an outbound citation graph). Shifted forecast: No (redirected to disposition/era/docket queries).

2. **Third Circuit parallel-citation probe**
   - Command: `uv run fedcourts query --court ca3 --citation "460 U.S. 780" --citation "504 U.S. 428" --limit 15`
   - Footprint: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Surfaced: 0 rows (`ca3` rows carry no own-citation column entries). Shifted forecast: No.

3. **Recent SCOTUS GVR dispositions**
   - Command: `uv run fedcourts query --court scotus --disposition gvr --limit 10`
   - Footprint: `ranged corpus reads: 40 GET(s), 10354688 byte(s)`
   - Surfaced: 10 recent OT2025/OT2026 GVR dispositions, including post-CVSG GVR `scotus/73278467` (*Roybal v. Griffith*, No. 25-442, `cvsg_date: "2026-06-30"`, `distribution_count: 3`, `date_cert_granted: "2026-11-09"`).
   - Shifted forecast: Yes — confirmed both (a) that post-CVSG dockets receive a fresh conference distribution entry once the SG brief is in (supporting `relist-increment = 0.97` from frozen `distribution_count = 2`) and (b) a concrete residual allowance for post-CVSG GVR outcomes (`summary-disposition-route = 0.07`).

4. **Recent SCOTUS denied dispositions**
   - Command: `uv run fedcourts query --court scotus --disposition denied --limit 30`
   - Footprint: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Surfaced: 30 recent denied SCOTUS dockets from November–December 2026 under `sal-v10`, confirming typical low-distribution denial trajectories on non-CVSG petitions.
   - Shifted forecast: Minor calibration check on `sal-v10` scoring conventions.

5. **Companion petition lookup (No. 25-962, *Republican National Committee v. Eakin*)**
   - Command: `uv run fedcourts query --court scotus --docket-number 25-962 --include-open`
   - Footprint: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Surfaced: `scotus/73281002` (*Republican National Committee, et al. v. Bette Eakin, et al.*, No. 25-962), confirming open status as of `last_live_polled: 2026-12-03`, `cvsg_date: "2026-06-29"`, `distribution_count: 2`, `salience_version: "sal-v10"`.
   - Shifted forecast: Confirmed symmetrical posture with `record/related/25-962.json`.

6. **2020s SCOTUS plenary grants**
   - Command: `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 15`
   - Footprint: `ranged corpus reads: 0 GET(s), 0 byte(s)` (also ran once earlier after a flag-syntax retry at `40 GET(s)` / cached)
   - Surfaced: 15 recent SCOTUS plenary grants through December 4, 2026, including Third Circuit grant `scotus/73272488` (*Abrams v. United States*, No. 25-1236, granted Dec. 4, 2026) and post-CVSG plenary grant `scotus/73280982` (*Robinhood Markets, Inc. v. Sodha*, No. 25-944, `cvsg_date: "2026-06-01"`, `distribution_count: 3`, granted Nov. 13, 2026).
   - Shifted forecast: Yes — reinforced the post-CVSG `distribution_count` increment mechanics (`2 -> 3+`) and recent OT2026 post-CVSG plenary-grant cadence.

## 2. CourtListener MCP Searches

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="Ritter v. Migliori")` -> 0 hits under exact `case_name` filter.
2. `mcp_courtlistener_search(type="o", court="scotus", q='"Ritter v. Migliori"')` -> 0 hits in opinion index.
3. `mcp_courtlistener_search(type="o", court="scotus", q='"Republican Party of Pennsylvania v. Degraffenreid"')` -> 3 hits, surfacing *Bost v. Illinois State Board of Elections*, 146 S. Ct. 513 (Jan. 14, 2026) (Chief Justice Roberts's opinion addressing candidate standing in mail-ballot challenges), which informed our analysis of why Pennsylvania's sovereign presence in No. 25-967 complements the RNC's private-intervenor petition in No. 25-962.
4. `mcp_courtlistener_search(type="o", court="scotus", q="Migliori Alito 3146.6")` -> 0 hits (relied directly on the citations to *Ritter v. Migliori*, 142 S. Ct. 1824 (2022), and 143 S. Ct. 297 (2022), already verified in `sg-invited-brief.txt`, `petition.txt`, and `decision-below.txt`).

## 3. Forward-Mode Live Docket and Parallel State-Court Status Checks

1. **`google_web_search`: `"Baxter v. Philadelphia Board of Elections" Pennsylvania Supreme Court 2026`**
   - Surfaced: Confirmed that *Baxter v. Philadelphia Board of Elections* (`1 EAP 2025` and `2 EAP 2025`, argued September 2025 before the Pennsylvania Supreme Court on whether the mail-ballot dating requirement violates Pennsylvania's Free and Equal Elections Clause) remained pending without a merits decision as of December 5, 2026 (consistent with the Solicitor General's December 2, 2026 representation at `sg-invited-brief.txt` p. 22).
   - Shifted forecast: Confirmed no intervening mooting decision came down between December 2 and December 5, 2026, leaving *Baxter* as a live prospective vehicle risk (~10–12% drag) rather than a realized mootness event.

2. **`google_web_search`: `"25-967" "25-962" "Eakin" Supreme Court 2026` & `web_fetch` of `https://www.supremecourt.gov/docket/docketfiles/html/public/25-967.html`**
   - Surfaced: Verified factual procedural status through December 5, 2026 — no party supplemental briefs, withdrawals, or conference distributions had been docketed after the Solicitor General's invited brief entry (`Dec 02 2026`). No third-party forecasts or commentary were consulted or used.
   - Shifted forecast: Confirmed the December 3, 2026 snapshot reflects the complete live docket state as of run time.
