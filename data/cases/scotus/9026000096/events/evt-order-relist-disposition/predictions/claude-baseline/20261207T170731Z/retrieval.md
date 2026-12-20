# Retrieval log

Corpus:
- `uv run fedcourts query --help` (flag reference).
- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error ("Unknown era 'modern'"); no rows.
- `uv run fedcourts query --court scotus --docket-number 26-109` — returned the companion Simplot row (open; counsel Estrada for petitioner). `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 5` — five recent GVR rows (mostly criminal holds; no bearing). `ranged corpus reads: 31 GET(s), 8060928 byte(s)`
- `metrics/statpack.md`: relist-count, CVSG, amicus-count cuts and the sal-v10 band table.

Web search (`websearch` MCP):
- "H.R. 880 Simplot Shoshone-Bannock land exchange bill Blackrock Congress 2026" — Idaho Conservation League (2026-11-11), Idaho State Journal, Idaho Capital Sun / Yahoo (2026-12-03): § 1091(b) of the Senate FY2027 NDAA would ratify the Blackrock land patent; bill reported in the Senate, not yet advanced.
- "NDAA fiscal year 2027 conference final text Simplot land patent ratify Shoshone-Bannock December 2026" — Turtle Talk (2026-10-30) and the same news items; nothing on final passage.

No result claimed a disposition of this petition, and no third-party forecast of it surfaced.

CourtListener MCP: not used.
