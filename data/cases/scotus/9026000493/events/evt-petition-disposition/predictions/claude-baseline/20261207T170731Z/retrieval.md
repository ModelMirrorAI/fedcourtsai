# Retrieval log

- `uv run fedcourts query --help` — read usage.
- `uv run fedcourts query --court scotus --disposition granted --era roberts --limit 5` — returned ranked granted priors (output truncated in my view; not relied on). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 26-644` — returned the cross-petition row (Marin Lopez v. Eduardo Ramirez, counsel Paul Hughes, no disposition); the transfer line was not captured in my truncated view.
- `metrics/statpack.md` — modern cert dispositions, relist-count, CVSG and amicus cuts, sal-v10 band table.
- `websearch` `web_search`: "Lopez v. Ramirez Fifth Circuit qualified immunity mediation order collateral order rehearing en banc denied Smith Ho dissent" — returned the Fifth Circuit's published en banc denial (7–10 poll; Smith joined by Duncan, and Ho, dissenting) and the panel opinions. No forecast or disposition of this petition surfaced.
- No CourtListener MCP calls.
