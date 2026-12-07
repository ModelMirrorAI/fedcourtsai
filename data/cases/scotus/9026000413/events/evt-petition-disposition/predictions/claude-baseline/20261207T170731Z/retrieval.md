# Retrieval log

Corpus (`fedcourts`):
- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --docket-number 25-1427` — refused (needs `--court`).
- `uv run fedcourts query --court scotus --disposition granted --era roberts` — usage error (era must be a decade token); not re-run, no free-text or topic filter would have helped.
- `uv run fedcourts query --court scotus --docket-number 25-1383 --include-open` — *Indian Harbor v. Town of Vinton*, open, distribution_count 2. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-1427 --include-open` — *Independent Specialty v. Apex Hospitality*, dismissed 2026-10-20 after one distribution. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `metrics/statpack.md` — salience-band segment table (sal-v10), relist-count and CVSG cuts.

Web fetches (supremecourt.gov docket pages):
- No. 25-1383: response requested Jul. 27; BIO Aug. 26; reply Sep. 9; two amicus briefs; distributed for 11/6/2026; "Rescheduled" Nov. 3.
- No. 26-413 (this case): same entries as the snapshot, nothing later.
- No. 26-507 (*Jump Trading v. Kim*): petition Oct. 8; response time extended to Dec. 14, 2026.

Web search (`websearch` server), two queries:
- "Town of Vinton" "Indian Harbor" Supreme Court certiorari … — a CPR news item describing the petition and BIO arguments, the cert reply, the Fifth Circuit opinion, the docket page.
- "Kim v. Jump Trading" Seventh Circuit equitable estoppel … — the Seventh Circuit opinion, summaries, and the No. 26-507 petition with its questions presented.

No CourtListener MCP calls. No forecast of this case and no claim of a disposition surfaced.
