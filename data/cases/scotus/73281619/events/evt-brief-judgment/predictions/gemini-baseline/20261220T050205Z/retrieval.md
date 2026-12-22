# Retrieval Log (`retrieval.md`)

All retrieval calls honored the cell's cutoff (`2026-12-17`) and never queried for post-cutoff developments, outcomes, or external forecasts of `scotus/73281619`.

## 1. Local CLI Inspection & Failed Flag-Syntax Attempts (`fedcourts`)

1. `uv run fedcourts paths --court scotus --docket 73281619 --event evt-brief-judgment --role predictor` and `uv run fedcourts query --help`
   - Confirmed cell paths and inspected CLI options (no corpus transfer).
2. `uv run fedcourts query --case-id scotus/71895448 --before 2026-12-17 --full` (attempted before checking exact flag names)
   - Failed with CLI usage error (`No such option: --case-id`); no corpus transfer.
3. `uv run fedcourts query --stage merits --qp "religious" --before 2026-12-17 --limit 15`
   - Failed with CLI usage error (`No such option: --stage`); no corpus transfer.
4. `uv run fedcourts query --stage merits --party "Kentucky" --before 2026-12-17 --limit 10`
   - Failed with CLI usage error (`No such option: --stage`); no corpus transfer.

## 2. Corpus Lookups (`fedcourts query`)

1. Hydrating `similar-questions.json` hit #1 (`23-1197`, `scotus/71895448`):
   - Command: `uv run fedcourts query --court scotus --docket-number 23-1197 --decided-before 2026-12-17 --full`
   - Transfer line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned: *Damon Landor v. Louisiana Department of Corrections and Public Safety, et al.*, No. 23-1197, cert granted `2025-06-23`, decided `2026-06-23`, `merits_judgment: "affirmed"`, `has_opinion: false`.
2. Hydrating `similar-questions.json` hit #2 (`21-5592`, `scotus/60829889`):
   - Command: `uv run fedcourts query --court scotus --docket-number 21-5592 --decided-before 2026-12-17`
   - Transfer line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned: *John H. Ramirez v. Bryan Collier, Executive Director, Texas Department of Criminal Justice, et al.*, No. 21-5592, decided `2022-03-24`, `merits_judgment: "reversed"`.
3. Recent SCOTUS religious-accommodation merits priors (*Catholic Charities*, *Mahmoud*, *Groff*):
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment any --case-name "Catholic Charities" --decided-before 2026-12-17`
   - Transfer line: `ranged corpus reads: 118 GET(s), 30932992 byte(s)`
   - Returned: *Catholic Charities Bureau, Inc., et al. v. Wisconsin Labor & Industry Review Commission, et al.*, No. 24-154, decided `2025-06-05`, `merits_judgment: "reversed"` (originating from Supreme Court of Wisconsin).
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment any --case-name "Mahmoud" --decided-before 2026-12-17`
   - Transfer line: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Returned: *Tamer Mahmoud, et al. v. Thomas W. Taylor, et al.*, No. 24-297, decided `2025-06-27`, `merits_judgment: "reversed"`.
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment any --case-name "Groff" --decided-before 2026-12-17`
   - Transfer line: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Returned: *Gerald E. Groff v. Louis DeJoy, Postmaster General*, No. 22-174, decided `2023-06-29`, `merits_judgment: "vacated"`.
4. 2020s `vacated` and `reversed` merits priors:
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment vacated --era 2020s --decided-before 2026-12-17 --limit 25`
   - Transfer line: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Returned 25 recent `vacated` merits rows (e.g., *Chatrie*, *Pung*, *Moody v. NetChoice*, *Groff*).
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment reversed --era 2020s --decided-before 2026-12-17 --limit 25`
   - Transfer line: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Returned 25 recent `reversed` merits rows (e.g., *Salazar*, *NRSC v. FEC*, *Catholic Charities*, *Mahmoud*).
5. State-court threshold-framework remands (*Sheetz*, *Counterman*, *Smith v. Arizona*):
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment any --case-name "Sheetz" --decided-before 2026-12-17`
   - Transfer line: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Returned: *George Sheetz v. County of El Dorado, California*, No. 22-1074, decided `2024-04-12`, `merits_judgment: "vacated"`.
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment any --case-name "Counterman" --decided-before 2026-12-17`
   - Transfer line: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Returned: *Billy Raymond Counterman v. Colorado*, No. 22-138, decided `2023-06-27`, `merits_judgment: "vacated"`.
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment any --case-name "Smith v. Arizona" --decided-before 2026-12-17`
   - Transfer line: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Returned: *Jason Smith v. Arizona*, No. 22-899, decided `2024-06-21`, `merits_judgment: "vacated"`.
6. Additional religious-liberty state/federal comparison priors (*Fulton*, *Carson*, *Espinoza*):
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment any --case-name "Fulton" --decided-before 2026-12-17`
   - Transfer line: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Returned: *Sharonell Fulton, et al. v. City of Philadelphia*, No. 19-123, `merits_judgment: "reversed"`.
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment any --case-name "Carson" --decided-before 2026-12-17`
   - Transfer line: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Returned: *David Carson, as Parent and Next Friend of O. C., et al. v. A. Pender Makin*, No. 20-1088, `merits_judgment: "reversed"`.
   - Command: `uv run fedcourts query --court scotus --disposition granted --merits-judgment any --case-name "Espinoza" --decided-before 2026-12-17`
   - Transfer line: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Returned: *Kendra Espinoza, et al. v. Montana Department of Revenue, et al.*, No. 18-1195, `merits_judgment: "reversed"`.

## 3. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `filed_before="2026-12-17"`, `q='RLUIPA "substantial burden" OR "Spending Clause" Landor'`)
   - Returned 3 opinions, led by *Damon Landor v. Louisiana Department of Corrections and Public Safety*, No. 23-1197, 146 S. Ct. 1931 (June 23, 2026) (`opinion_id=11347209`), confirming a 6–3 affirmance authored by Justice Gorsuch with Justice Jackson dissenting (joined by Justices Sotomayor and Kagan).
2. `mcp_courtlistener_read_document` (`opinion_id=11347209`, `chunk_index=[0, 1]`, `chunk_size=8000`)
   - Read the syllabus and opening text of *Landor* (June 23, 2026), confirming that *Landor* turned specifically on RLUIPA's Spending Clause clear-statement rule barring implied individual-capacity money-damages liability against non-recipient state employees, and confirming the pro-RLUIPA posture of Justices Jackson, Sotomayor, and Kagan in dissent.
3. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `filed_before="2026-12-17"`, `q='"Catholic Charities Bureau" OR "Mahmoud v. Taylor" OR "Groff v. DeJoy" OR "Ramirez v. Collier" OR "Holt v. Hobbs"'`)
   - Returned 41 hits including *Groff v. DeJoy*, 600 U.S. 447 (2023) (9–0 vacatur authored by Justice Alito, concurrence by Justice Sotomayor joined by Justice Jackson), *Ramirez v. Collier*, 595 U.S. 411 (2022) (8–1 reversal authored by Chief Justice Roberts, concurrences by Justices Sotomayor and Kavanaugh, dissent by Justice Thomas), and *Holt v. Hobbs*, 574 U.S. 352 (2015) (9–0 reversal authored by Justice Alito, concurrences by Justices Ginsburg and Sotomayor).
4. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `filed_before="2026-12-17"`, `q='"2000cc" "land use" OR "substantial burden"'`)
   - Returned 14 hits confirming no prior plenary SCOTUS merits opinion interpreting RLUIPA's land-use substantial-burden provision (§ 2000cc(a)).
5. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `filed_before="2026-12-17"`, `q='"vacate the judgment of the Supreme Court of" "remand for further proceedings"'`)
   - Returned 6 hits illustrating SCOTUS vacatur-and-remand phrasing on certiorari to state supreme courts.
6. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `filed_before="2026-12-17"`, `q='"Catholic Charities Bureau" OR ("Mahmoud" "Montgomery County")'`)
   - Confirmed *Catholic Charities Bureau, Inc. v. Wisconsin Labor & Industry Review Commission* (No. 24-154) and *Mahmoud v. Taylor* (No. 24-297) entries prior to cutoff.

## 4. Web Searches

None attempted.

## 5. How Retrieval Moved the Forecast

- Reading *Landor* (June 23, 2026) directly showed two critical facts: (1) respondents' attempt to defeat MSJB's RLUIPA defense via *Landor*'s Spending Clause clear-statement holding is a steep uphill climb because *Landor* addressed implied third-party money damages rather than express statutory text (§ 2000cc-5(7)(B)) or § 2000cc(a)(2)(C)'s Fourteenth Amendment individualized-assessment hook; and (2) Justices Jackson, Sotomayor, and Kagan formed the pro-RLUIPA dissent in *Landor* and joined 9–0 holdings in *Groff* and *Catholic Charities*, supporting a 9–0 vacatur lineup if the majority adopts the Solicitor General's intermediate standard.
- Checking *Groff v. DeJoy*, *Sheetz v. County of El Dorado*, *Counterman v. Colorado*, and *Smith v. Arizona* in the corpus confirmed that when SCOTUS repudiates a lower court's threshold legal test (including on review of state appellate courts) and remands for application of a clarified standard and unadjudicated downstream defenses, the judgment resolves as **`vacated`** rather than `reversed`—aligning directly with the explicit prayer for vacatur in both petitioner's and the Solicitor General's merits briefs and shifting my modal `judgment` call from `reversed` to **`vacated`** (`0.52` vs. `0.31`).
