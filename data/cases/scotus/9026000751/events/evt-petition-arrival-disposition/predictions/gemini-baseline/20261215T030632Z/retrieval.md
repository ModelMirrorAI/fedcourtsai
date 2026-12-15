# Retrieval Log — `scotus/9026000751` (`evt-petition-arrival-disposition`)

Mode: `forward` (`decided_before: null`, snapshot `2026-12-15`).

## Corpus CLI Lookups (`fedcourts query`)

1. **`uv run fedcourts query --court scotus --docket-number 25-1374`**
   - Transfer stderr: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
   - Purpose & result: Looked up petitioner's related Supreme Court docket `No. 25-1374` (*Aisha Trimble v. United States*, cited in `petition.txt` under *Related Proceedings*). Returned 1 row (`scotus/73500276`): filed `2026-06-11` from CA5 `No. 25-10921`, `response_requested: null`, `response_filed_at: null`, `cvsg_date: null`, distributed `2026-09-28` (`distribution_count: 1`), `disposition: "denied"` on `2026-10-05` (`salience_score: 0.0337`, `salience_version: "sal-v10"`).

2. **`uv run fedcourts query --court scotus --era 2020s --limit 10`**
   - Transfer stderr: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Purpose & result: Sampled 10 recent resolved `2020s` SCOTUS cert petitions (`25-1360`, etc.) to inspect `sal-v10` distribution counts and disposition metadata on current-Term resolved petitions.

3. **`uv run fedcourts query --court scotus --disposition dismissed --era 2020s --limit 5`**
   - Transfer stderr: `ranged corpus reads: 28 GET(s), 7274496 byte(s)`
   - Purpose & result: Checked `distribution_count` behavior on `2020s` dismissed SCOTUS cert petitions (`25-311`, `26-5890`, `26-5920`, `26-5921`, `25-1255`), confirming that Rule 46 voluntary dismissals prior to initial conference distribution resolve with `distribution_count: 0` (e.g., `25-1255`), whereas petitions reaching conference resolve with `distribution_count >= 1`.

## CourtListener MCP Lookups

1. **`mcp_courtlistener_search`** (`type="o"`, `court="ca5"`, `case_name="Trimble v. United States"`, `num_results=5`)
   - Result: Returned 1 published Fifth Circuit opinion from 1992 (*United States v. Trimble*, 973 F.2d 924, No. 92-1059) because default status filtering omitted unpublished decisions.

2. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `q=""Rule 4(i)" OR "civil-process clerk""`, `num_results=5`)
   - Result: Returned 3 Supreme Court opinions (*Republic of Sudan v. Harrison*, 587 U.S. 1 (2019); *Henderson v. United States*, 517 U.S. 654 (1996); *Becker v. Montgomery*, 532 U.S. 757 (2001)), confirming no Supreme Court controversy or split over Rule 4(i)(1)(A)(ii)'s civil-process-clerk addressing requirement.

3. **`mcp_courtlistener_search`** (`type="o"`, `court="ca5"`, `docket_number="25-10921"`, `stat_Published=true`, `stat_Unpublished=true`, `num_results=5`)
   - Result: Returned 1 unpublished Fifth Circuit opinion: *Trimble v. United States*, No. `25-10921`, filed `2026-02-16` (cluster `10794713`, opinion `11261363`).

4. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `docket_number="24-808"`, `num_results=5`)
   - Result: Returned *Coney Island Auto Parts Unlimited, Inc. v. Burton*, 146 S. Ct. 579 (No. `24-808`, decided `2026-01-20`, cluster `10776752`), cited by petitioner on Rule 60(b)(4) / void judgments.

5. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `docket_number="25-767"`, `num_results=5`)
   - Result: Returned *Daren K. Margolin v. National Association of Immigration Judges*, 146 S. Ct. 1285 (No. `25-767`, decided `2026-05-26`, per curiam, cluster `11074624`), cited by petitioner on party-presentation/jurisdictional review.

6. **`mcp_courtlistener_read_document`** (`opinion_id=11261363`)
   - Result: Read full opinion text (6,653 characters) of *Trimble v. United States*, No. `25-10921` (5th Cir. Feb. 16, 2026) (per curiam: Richman, Southwick, and Willett, JJ.), confirming that the Fifth Circuit previously affirmed a without-prejudice Rule 12(b)(5) dismissal of petitioner's parallel suit (N.D. Tex. No. `3:24-CV-1615`) on the identical Rule 4(i)(1)(A)(ii) mailing defect and refusal to accept government counsel's offers to cure service.

## Web Searches

- None attempted (`websearch` MCP, `google_web_search`, and `web_fetch` were not called).
