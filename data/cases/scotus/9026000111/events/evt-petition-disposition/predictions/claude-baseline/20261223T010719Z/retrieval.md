# Retrieval log

- `websearch` `web_search`: "Nielsen v. Watanabe Supreme Court No. 25-417 Bivens oral argument" — returned the argument transcript link (Nov. 9, 2026), the petitioner's merits brief and cert reply snippets, and a social-media argument summary. Used only to confirm the case was argued, the QP, and that the SG supported the petitioner. No forecast of this case surfaced.
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --disposition gvr --era modern` — refused (unknown era token).
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 5` — 5 GVR rows; `ranged corpus reads: 38 GET(s), 9961472 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 25-417` — the Nielsen v. Watanabe row; `ranged corpus reads: 18 GET(s), 4718592 byte(s)`.
- `metrics/statpack.md` — relist-count cut and federal class/band rows.
- No CourtListener MCP lookups.
