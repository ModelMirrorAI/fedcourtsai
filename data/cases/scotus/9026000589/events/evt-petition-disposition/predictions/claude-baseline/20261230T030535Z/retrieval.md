# Retrieval log

Provisioned inputs read: snapshot `2026-12-30.json`, `context.json`, `event.yaml`, `related/26-594.json`, `questions-presented.txt`, `cert-reply.txt` (full), `decision-below.txt` (full), `lower-court-docket.txt`, `brief-in-opposition.txt` and `petition.txt` (in part), the case summary of 2026-12-22, `metrics/statpack.md` (band table; relist, CVSG and amicus cuts).

Corpus:
- `uv run fedcourts query --help`
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 8` — rejected with a usage message (the `--era` value is a decade such as `2020s`); not re-issued.
- `uv run fedcourts query --court scotus --docket-number 26-210` — returned Trump v. Thakur: distributed once (conference of 2026-11-13), denied 2026-11-16. Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. The rejected query above printed no transfer line.

CourtListener MCP:
- `search` (opinions, scotus, filed after 2025-09-01, query on Tucker Act grant terminations) — 0 results. No further calls: the interim orders the petition relies on are described consistently by both sides, and the forecast turns on certworthiness rather than on a disputed reading of them.

Web search (`websearch`):
- "Supreme Court denies certiorari Trump v. Thakur Tucker Act grant terminations November 2026" — snippets confirming the 2026-11-16 denial, reported as without noted dissents, and that Thakur's question presented was a First Amendment one. One result was a model-odds page about a different question (when the Thakur litigation ends); it is not a forecast of this petition and I did not use it.
- "Zeldin v. Climate United Fund certiorari petition Tucker Act Greenhouse Gas Reduction Fund Supreme Court" — returned the parties' own filings and a litigation-database entry describing the petition; nothing beyond the provisioned record.
