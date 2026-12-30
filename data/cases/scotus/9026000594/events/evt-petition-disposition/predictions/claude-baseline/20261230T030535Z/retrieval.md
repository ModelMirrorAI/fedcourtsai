# Retrieval log

Corpus / base rates
- Read `metrics/statpack.md` (relist, CVSG, amicus cuts; salience band table sal-v10).
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --era modern --disposition granted --case-name "Tucker"` — rejected: `--case-name` needs `--merits-judgment any`.
- `uv run fedcourts query --court scotus --merits-judgment any --case-name "Department of Education"` — returned merits rows (not the interim *California* order); not used. stderr: `ranged corpus reads: 120 GET(s), 31457280 byte(s)`.
- `uv run fedcourts query --docket-number 26-589` — rejected: needs `--court`; not retried (the related docket was provisioned under `record/related/`).

Web search (`websearch` MCP), 3 calls
- "Zeldin v. Climate United Fund certiorari petition Solicitor General Tucker Act Greenhouse Gas Reduction Fund Supreme Court" — returned supremecourt.gov filings in 26-589 (petition TOC/QP snippet, SG Rule 15.5 waiver, reply snippet, state banks' BIO).
- "Supreme Court grants certiorari Tucker Act grant terminations Court of Federal Claims APA district court jurisdiction 2026" — commentary on *California* and *NIH v. APHA*; the 26-589 reply snippet.
- "Supreme Court grants review Tucker Act grant termination case argument \"Court of Federal Claims\" certiorari granted October Term 2026" — 26-589 BIO and petition snippets; no pending merits case on the question identified.

No forecast of this case and no disposition claim surfaced.

CourtListener MCP: no call made. The decision below was provisioned and matches the petition; the forecast turns on the companion petition's prospects rather than on a precedent or split I needed to read.
