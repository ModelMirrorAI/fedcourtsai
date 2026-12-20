# Retrieval log

Corpus:
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --docket-number 25-1383` / `25-1427` (no `--court`) — refused: usage error (needs `--court`).
- `uv run fedcourts query --court scotus --docket-number 25-1383 --include-open` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`; Indian Harbor v. Town of Vinton, open, distribution_count 2.
- `uv run fedcourts query --court scotus --docket-number 25-1427 --include-open` — `ranged corpus reads: 1 GET(s), 262144 byte(s)`; Independent Specialty v. Apex Hospitality, dismissed 2026-10-20.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 3` — `ranged corpus reads: 33 GET(s), 8585216 byte(s)`; three unrelated granted rows, not used.
- `metrics/statpack.md` — salience-band tables (sal-v10).

Web:
- `websearch` server: `"Indian Harbor Insurance" "Town of Vinton" 25-1383 certiorari Supreme Court` — 5 results (Law360 case page snippet, 25A1099 application, CPR article of 2026-09-08, the Court's docket page for 25-1383, the 26-53 petition). No forecast of this case surfaced.
- WebFetch supremecourt.gov docket 25-1383 — entries through "Nov 03 2026 Rescheduled."
- WebFetch supremecourt.gov docket 26-413 (this case) — same entries as the snapshot, last "Nov 12 2026 Response Requested."
- WebFetch supremecourt.gov docket 26-53 — BIO, reply, rescheduled Aug 27 and Nov 3.

CourtListener MCP: not used.
