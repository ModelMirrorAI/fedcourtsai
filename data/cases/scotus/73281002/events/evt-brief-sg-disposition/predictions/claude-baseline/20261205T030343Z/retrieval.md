# Retrieval log

- `uv run fedcourts query --help` — read flags.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — printed usage/help text rather than rows (the `--era` value or flag form was evidently not accepted); stderr line shown: `ranged corpus reads: 21 GET(s), 5505024 byte(s)` (this line appeared between the two commands' output, so it may belong to the next query). Not used.
- `uv run fedcourts query --court scotus --docket-number 25-967` — returned the companion row (Pennsylvania v. Eakin, scotus/73281009); confirmed it is the Commonwealth's parallel petition. Its docket state was read from the provisioned `record/related/25-967.json`.
- `metrics/statpack.md` — "Cert petitions by CVSG status (paid scored segment)": cvsg n=186, 166 resolved, denied 62.0%, granted 29.5%, gvr 6.0%, dismissed 2.4%.
- Web search: "Baxter v. Philadelphia Board of Elections Pennsylvania Supreme Court decision mail ballot date requirement Free and Equal Elections Clause" — results (statedemocracy.law.wisc.edu, aclu.org, statesunited.org, votebeat.org, politicspa.com, statecourtreport.org) gave background through 2025 only; no final Pennsylvania Supreme Court ruling surfaced. No forecast of this case surfaced.
- No CourtListener MCP calls.
