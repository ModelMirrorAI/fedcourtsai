# Retrieval log

- `uv run fedcourts query --help` (usage).
- `uv run fedcourts query --court scotus --docket-number 26-644` — returned the open cross-petition row (no distribution, no disposition). `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 26-493` — returned this docket's own open row (one distribution, no disposition). `ranged corpus reads: 1 GET(s), 262144 byte(s)`.
- `metrics/statpack.md` — salience-band tables (sal-v10) read for the baseline band.
- `websearch` MCP: `"Lopez v. Ramirez" 26-644 certiorari Fifth Circuit qualified immunity mediation collateral order` — returned the Fifth Circuit panel opinions and the published en banc denial with dissents (snippets only).
- `websearch` MCP: `"Lopez v. Ramirez" "26-644" petition for a writ of certiorari question presented` — nothing relevant.
- WebFetch supremecourt.gov docket page for 26-644 (two URL forms) — one entry (cross-petition filed Nov 13, 2026) and document links.
- WebFetch supremecourt.gov docket page for 26-493 — same four entries as the snapshot; no disposition.
- WebFetch of the 26-644 conditional cross-petition PDF — came back as binary; read with `uv run fedcourts pdf-text` (question presented and table of contents only).
- No CourtListener MCP calls.
