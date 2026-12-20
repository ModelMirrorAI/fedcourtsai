# Retrieval log

Corpus (`uv run fedcourts ...`):
- `query --help` — read the interface.
- `query --court scotus --docket-number 26-536` — this docket's own row (open, distribution_count 1, conference 2027-01-08). `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `query --court scotus --disposition granted --era modern` — rejected: unknown era token; printed the interface. Not re-issued.
- `query --court scotus --docket-number 25-1017` — RNC v. Mi Familia Vota: granted 2026-06-29, 2 distributions. `ranged corpus reads: 1 GET(s), 262144 byte(s)`.
- `query --court scotus --docket-number 25-1019` — Petersen v. Mi Familia Vota: no disposition recorded. `ranged corpus reads: 0 GET(s), 0 byte(s)`.
- `query --court scotus --docket-number 25-1022` — Arizona v. Promise Arizona: no disposition recorded. `ranged corpus reads: 0 GET(s), 0 byte(s)`.
- `metrics/statpack.md` — salience-band, relist-count and CVSG cuts.

Web search (`websearch` MCP):
1. Query on the Arkansas wet-signature petition — returned a petition-tracker post restating the docket and QP, news coverage of the Eighth Circuit ruling and rehearing denial, and case-law pages for the decision below (including the dissent). No disposition claim, no forecast of this case.
2. Query on Mi Familia Vota v. Fontes at the Supreme Court — returned that certiorari was granted 29 June 2026 and argument set for 8 Dec 2026.
3. Query on the questions presented in No. 25-1017 — returned the NVRA/consent-decree questions. One result page carried a third-party "pre-decision estimate" for No. 25-1017 (a different case); disregarded.

CourtListener MCP: no calls (decision below and lower-court docket were provisioned).
