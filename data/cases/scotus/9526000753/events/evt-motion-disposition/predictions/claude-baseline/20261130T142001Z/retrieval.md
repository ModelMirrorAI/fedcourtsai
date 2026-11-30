# Retrieval log

Committed base rates: `metrics/statpack.md`, "The interim docket (applications)" and its "Substantive applications by applicant class" table.

Corpus CLI (all via `uv run fedcourts query`):

1. `--help` — read the interface.
2. `--court scotus --docket-number 26-6246` — the linked certiorari petition: filed 2026-11-29, undistributed, no disposition. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
3. `--court scotus --docket-number 26-76` — Jackson v. Florida: pending, 3 distributions, conference 2026-12-11. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
4. `--court scotus --docket-number 26-78` — Hunt v. Florida: pending, 2 distributions, conference 2026-12-11. `ranged corpus reads: 0 GET(s), 0 byte(s)`
5. `--court scotus --docket-number 25-6623` — Kian v. Florida: granted case with heavy amicus participation; row confirms it is non-capital and pending. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
6. `--court scotus --era modern --disposition granted --include-applications --limit 5` — failed: usage error, `modern` is not an era token. No rows.
7. `--court scotus --era 2020s --disposition denied --include-applications --limit 6` — six recent denials, including Overton v. Florida (26A686, capital stay, referred, no response requested, denied 2026-11-19) and its petition 26-6154. `ranged corpus reads: 3 GET(s), 786432 byte(s)`

No CourtListener MCP calls and no web searches.
