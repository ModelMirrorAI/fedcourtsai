# Retrieval Log

Mode: `forward` (`DECIDED_BEFORE` unset; `decided_before: null` in `record/context.json`). No forecasts or odds for this case were sought or encountered.

## 1. Corpus Queries (`fedcourts query`)

1. **Recent 2020s granted SCOTUS petitions:**
   - Command: `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`
   - Transfer stderr: `ranged corpus reads: 41 GET(s), 10616832 byte(s)`
   - Result: Returned 10 recent OT2025/OT2026 granted petitions, including `scotus/73280982` (`25-944`, *Robinhood Markets, Inc. v. Sodha*, `cvsg_date: 2026-06-01`, `date_cert_granted: 2026-11-13`, `distribution_count: 3`).

2. **Citation lookup for *Watson v. Republican National Committee* (`609 U.S. 672`):**
   - Command: `uv run fedcourts query --court scotus --citation "609 U.S. 672" --limit 5`
   - Transfer stderr: `ranged corpus reads: 15 GET(s), 3932160 byte(s)`
   - Result: 0 rows matched on U.S. Reports page cite (live-slice opinion citations not yet populated with bound U.S. volume/page).

3. **Attempted party/attorney filter query (rejected CLI option):**
   - Command: `uv run fedcourts query --court scotus --party "Republican National Committee" --limit 15`
   - Transfer stderr: none (CLI usage error: `No such option: --party`).
   - Result: Failed immediately with flag-usage help message before touching the corpus.

4. **Vide companion petition `25-967` (*Pennsylvania v. Bette Eakin, et al.*):**
   - Command: `uv run fedcourts query --court scotus --docket-number 25-967 --include-open`
   - Transfer stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: Returned open row `scotus/73281009` (`25-967`, `cvsg_date: 2026-06-29`, `distribution_count: 2`, `salience_band: high`).

5. **Historical companion election-law petitions `19-1257` and `19-1258` (*Brnovich* / *Arizona Republican Party*):**
   - Command: `uv run fedcourts query --court scotus --docket-number 19-1257`
   - Transfer stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: Returned `scotus/63280673` (*Mark Brnovich, Attorney General of Arizona, et al. v. Democratic National Committee, et al.*, `disposition: granted`, `date_cert_granted: 2020-10-02`, `originating_docket_number: 18-15845`).
   - Command: `uv run fedcourts query --court scotus --docket-number 19-1258`
   - Transfer stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: Returned `scotus/63280674` (*Arizona Republican Party, et al. v. Democratic National Committee, et al.*, `disposition: granted`, `date_cert_granted: 2020-10-02`, `originating_docket_number: 18-15845`), confirming both state and party companion petitions from the same judgment below were granted together.

6. **Recent 2020s SCOTUS rows sweep (checking CVSG rows):**
   - Command: `uv run fedcourts query --court scotus --era 2020s --limit 200`
   - Transfer stderr: `ranged corpus reads: 112 GET(s), 29360128 byte(s)`
   - Result: Returned 200 recent resolved SCOTUS petitions (mostly November/December 2026 conference denials plus `25-944` *Robinhood Markets*, `cvsg: 2026-06-01`, `disposition: granted`, `distribution_count: 3`).

7. **2020s granted SCOTUS petitions sweep (checking CVSG grant distribution counts and timing):**
   - Command: `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 500`
   - Transfer stderr: `ranged corpus reads: 259 GET(s), 67895296 byte(s)`
   - Result: Returned 500 granted 2020s petitions, including 28 with `cvsg_date` set — notably the prior Term's May/June CVSG cycle granted in January 2026 (`24-1068 Monsanto`, `24-889 Hikma`, `24-856 Cisco`), each resolving at `distribution_count = 3`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `case_name="Baxter v. Philadelphia Board of Elections"`, `num_results=10`):
   - Returned 1 opinion: *Brian T. Baxter and Susan T. Kinniry v. Philadelphia Board of Elections*, 329 A.3d 483 (Pa. Commw. Ct. Oct. 30, 2024) (`cluster_id: 11152186`); no Pennsylvania Supreme Court merits decision found.
2. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Watson v. Republican National Committee"`, `num_results=5`):
   - Returned 2 clusters on docket `24-1260`: `cluster_id: 11144116` (146 S. Ct. 999, Dec. 15, 2025) and `cluster_id: 10881680` (146 S. Ct. 2165, June 29, 2026).
3. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10660943`):
   - Verified the Third Circuit judgment below: *Bette Eakin v. Adams County Board of Elections*, 149 F.4th 291 (3d Cir. Aug. 26, 2025), panel: Judges Freeman, Shwartz, and Smith.
4. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10881680`):
   - Retrieved syllabus and metadata for *Watson v. Republican National Committee*, No. 24-1260 (decided June 29, 2026; opinion by Justice Barrett on federal Election Day statutes and mail-ballot receipt deadlines).

## 3. Web Searches

1. `google_web_search` (`query='"Baxter v. Philadelphia Board of Elections" Pennsylvania Supreme Court 2025 2026'`):
   - Checked whether the Pennsylvania Supreme Court had issued a merits ruling in *Baxter v. Philadelphia Board of Elections* (Nos. 1 EAP 2025 & 2 EAP 2025, argued Sept. 10, 2025). Confirmed that as of December 5, 2026, *Baxter* remains pending and undecided in the Pennsylvania Supreme Court (with the November 1, 2024 stay of the Commonwealth Court's ruling still in place). No forecasts or stated odds surfaced.

## 4. Other Repository Context Consulted

- `metrics/statpack.md` and `metrics/statpack.json` (read-only verification of `sal-v10` segment structure and statpack base-rate cuts).
- `data/schedule/term-calendar.json` (read-only verification of OT2026 January 2027 conference distribution dates).
