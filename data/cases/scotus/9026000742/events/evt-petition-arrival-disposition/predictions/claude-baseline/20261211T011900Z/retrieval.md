# Retrieval log

**Web search (`websearch` MCP, 3 calls)**
1. "Supreme Court certiorari granted mandatory detention 1225(b)(2)(A) bond hearings entered without inspection Buenrostro-Mendez" — returned pages reporting cert granted Oct. 1, 2026 in Rhoney v. Barbosa da Cunha, No. 26-104, on the same question; lopsided circuit split.
2. "Supreme Court argument bond hearings immigrants \"1225(b)(2)(A)\" Solicitor General petition certiorari Yajure Hurtado November 2026" — same grant confirmed; QP of the lead case quoted.
3. "Rhoney v. Barbosa da Cunha No. 26-104 Supreme Court oral argument date briefs" — lead-case schedule (petitioner's brief filed Nov. 30, 2026; respondent's due Jan. 13, 2027; no argument date). Snippets also surfaced a forecasting page on a sibling petition (26-43) and third-party model odds on the lead case; not opened (see flags.json).

**Corpus (`uv run fedcourts query`)**
- `--court scotus --docket-number 26-104` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`; row shows granted 2026-10-01, one distribution (2026-09-28).
- `--court scotus --docket-number 25-1415` — `ranged corpus reads: 1 GET(s), 262144 byte(s)`; Putra v. Lopez-Campos, distributed 2026-09-28, no disposition (held pattern).
- `--court scotus --disposition gvr --era modern --limit 3` — usage error (unknown era); re-issued with `--era 2020s`: `ranged corpus reads: 25 GET(s), 6553600 byte(s)`; three recent GVR rows (criminal petitions GVR'd 2026-12-07), not used in the forecast.
- `uv run fedcourts query --help` — read.

**Committed statpack** — `metrics/statpack.md`: salience band table (sal-v10) and the federal row.

**CourtListener MCP** — no calls.
