# Retrieval log

- `metrics/statpack.md` — merits-docket section and per-Justice merits votes section (committed base rates).
- `uv run fedcourts query --court scotus --disposition granted --era roberts --limit 5` — returned usage/help text rather than rows (apparent usage error; output was truncated on my side, so I did not see which flag it rejected). Not retried.
- `uv run fedcourts query --court scotus --docket-number 24-433` — returned the row for the earlier petition in this litigation (HISA v. National Horsemen's, the petition GVR'd in 2025); read only the caption/counsel fields. stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --help` — read.
- No CourtListener MCP lookups and no web searches.
