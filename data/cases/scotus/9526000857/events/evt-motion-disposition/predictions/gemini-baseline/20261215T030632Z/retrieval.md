# Retrieval Log (`scotus/9526000857` — `evt-motion-disposition`)

All lookups beyond the provisioned snapshot (`2026-11-22.json`), `context.json`, `documents.json`, `application.txt`, and the committed statpack (`metrics/statpack.md`, `metrics/statpack.json`) are listed below, including two initial `fedcourts query` calls that timed out before era-scoping was added. No lookup sought the disposition of `26A857` or any third-party forecast of `26A857`, and no web search was executed.

## 1. Corpus CLI Lookups (`uv run fedcourts`)

1. **Path resolution (read-only helper):**
   - Command: `uv run fedcourts paths --court "scotus" --docket "9526000857" --event "evt-motion-disposition" --role predictor`
   - Result: Confirmed `case_id` (`scotus/9526000857`), `corpus` (`corpus/corpus.db`), and `event` (`data/cases/scotus/9526000857/events/evt-motion-disposition/event.yaml`). (No corpus transfer line.)

2. **CLI help inspection:**
   - Command: `uv run fedcourts query --help`
   - Result: Printed structured filter flags (`--court`, `--era`, `--disposition`, `--judge`, `--citation`, `--include-applications`, etc.). (No corpus transfer line.)

3. **Unscoped judge filter query (timed out):**
   - Command: `uv run fedcourts query --court scotus --judge Jackson --limit 15`
   - Stderr / output: `corpus service at http://127.0.0.1:8377 timed out after 180s — a slow corpus read, not a dead sidecar: ReadTimeout('timed out')` (Exit Code 1; ran concurrently with lookup 4 below without `--era`).

4. **Unscoped denied applications query (timed out):**
   - Command: `uv run fedcourts query --court scotus --disposition denied --include-applications --limit 15`
   - Stderr / output: `corpus service at http://127.0.0.1:8377 timed out after 180s — a slow corpus read, not a dead sidecar: ReadTimeout('timed out')` (Exit Code 1; ran concurrently with lookup 3 above without `--era`).

5. **Era-scoped 2020s SCOTUS priors:**
   - Command: `uv run fedcourts query --court scotus --era 2020s --limit 5`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 5 resolved December 2026 OT2026 SCOTUS rows (`25-1360` *Brumley v. Roake*, et al., all denied cert on `2026-12-14`).

6. **Era-scoped 2020s granted SCOTUS priors (including substantive applications):**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: Returned 10 recent OT2026 granted rows, including two granted substantive emergency applications showing full escalation-ladder profiles (`response_requested: true`, `referred_to_court: true`, `amicus_briefs: 1`): `26A560` (*Mullin v. Friends of the Ruidosa Church*, federal applicant, granted `2026-11-09`) and `26A512` (*Scanlan v. Coalition for Open Democracy*, New Hampshire state applicant from `ca1`, granted `2026-10-22`).

7. **Era-scoped 2020s denied SCOTUS priors (`--include-applications`):**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition denied --include-applications --limit 10`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 10 recent OT2026 denied rows (`25-1360`, `26-8`, `26-19`, `26-97`, `26-110`, `26-163`, `26-170`, `26-187`, `26-256`, `26-257`, all denied `2026-12-14`, including First Circuit and Massachusetts-related petitions such as `26-97` *Hellman v. Craven*).

## 2. CourtListener MCP Lookups

1. **RECAP docket search for underlying D. Mass. litigation (`mcp_courtlistener_search`):**
   - Parameters: `type="r"`, `court="mad"`, `docket_number="24-11698"`, `party_name="Pidge"`, `num_results=10`
   - Result: Matched 1 docket — *Pidge v. Healey*, U.S. District Court for the District of Massachusetts, No. `1:24-cv-11698` (`docket_id: 68910765`), assigned to Judge Nathaniel M. Gorton, filed `2024-07-02`, terminated `2025-02-20` (`28:1331 Fed. Question`).

2. **Massachusetts Supreme Judicial Court opinion search (`mcp_courtlistener_search`):**
   - Parameters: `type="o"`, `court="mass"`, `case_name="Pidge"`, `num_results=10`
   - Result: Matched 4 opinions, led by *Pidge v. The Governor*, `SJC 13894, 13902 & 13905`, filed `2026-10-22` (`cluster_id: 11042996`, `opinion_id: 11510697`), verifying the slip opinion reproduced in Appendix A of `application.txt` (along with three unrelated older Massachusetts opinions from 1952–1991).

3. **RECAP search across `mad` and `ca1` for `"Janet Pidge"` (`mcp_courtlistener_search`):**
   - Parameters: `type="r"`, `court=["mad", "ca1"]`, `party_name="Janet Pidge"`, `num_results=10`
   - Result: `0` matches (party indexed as `"Janet J. Pidge"` on RECAP).

4. **RECAP search across `mad` and `ca1` for `"Pidge"` (`mcp_courtlistener_search`):**
   - Parameters: `type="r"`, `court=["mad", "ca1"]`, `party_name="Pidge"`, `num_results=10`
   - Result: `0` matches when `court` was passed as a two-element list without `docket_number`.

5. **RECAP document-entry search on `1:24-cv-11698` (`mcp_courtlistener_search`):**
   - Parameters: `type="rd"`, `court="mad"`, `docket_number="1:24-cv-11698"`, `order_by="entry_date_filed desc"`, `num_results=20`
   - Result: Returned 20 of 38 docket entries in *Pidge v. Healey* (`1:24-cv-11698-NMG`), including Doc. 13 (Sept. 11, 2024 order granting IFP and directing an amended complaint), Doc. 15 (Oct. 10, 2024 amended complaint), Doc. 17 (Dec. 11, 2024 electronic order denying emergency motion for summary judgment and preliminary injunctive relief under Fed. R. Civ. P. 56(a) and 65(d)(1)(C) and noting lack of *Rooker-Feldman* jurisdiction to reverse a state eviction judgment under *Exxon Mobil*), and Docs. 19–20 (Feb. 19–20, 2025 Memorandum & Order and Order Dismissing Case).

6. **Read RECAP Doc. 19 in `1:24-cv-11698` (`mcp_courtlistener_read_document`):**
   - Parameters: `recap_document_id=430857325`
   - Result: Returned 483 characters containing only the 7-page PACER header lines (`Case 1:24-cv-11698-NMG Document 19 Filed 02/19/25 Page 1 of 7` through `Page 7 of 7`, scanned image PDF without extracted body text); relied instead on the docket entry text of Docs. 17, 19, and 20 from lookup 5.

## 3. Web Searches

None attempted.
