# Retrieval log

Corpus:
- `uv run fedcourts query --help` (usage).
- `uv run fedcourts query --court scotus --docket-number 25-581` — stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Returned the *St. Mary Catholic Parish v. Roy* row; I read only the start of the row (attorney list) and took its status from web search instead.
- `uv run fedcourts query --court scotus --disposition gvr --era roberts --limit 5` — rejected: `Unknown era 'roberts'` (usage error, no rows). Not re-issued.
- `metrics/statpack.md` — modern cert dispositions, relist, CVSG, amicus-count and salience-band cuts.

Web search (`websearch` MCP server), 3 calls:
- "St. Mary Catholic Parish v. Roy Supreme Court oral argument general applicability" — confirmed the case was argued in early November 2026 and its three questions presented.
- "West Virginia Supreme Court of Appeals Miranda G. vaccine religious exemption Equal Protection for Religion Act decision" — background on the state EPRA litigation; nothing reporting a decision.
- "Miller v. McDonald Second Circuit rehearing en banc denied Amish vaccine Park dissent" — confirmed en banc denial on November 17, 2026 with dissents by Judges Park and Menashi.

CourtListener MCP: not used.
