# Retrieval log

- Read committed `metrics/statpack.md` (interim docket section, applicant-class table) and `metrics/statpack.json` (`interim.terms` per-Term `finer_granted`/`finer_resolved`, Terms 2016–2025: 156/1337).
- `uv run fedcourts query --help` (usage text).
- `uv run fedcourts query --court scotus --include-applications --disposition denied --era modern` — rejected: unknown era `modern`.
- `uv run fedcourts query --court scotus --include-applications --disposition denied --era 2020s --limit 8` — stderr: `ranged corpus reads: 8 GET(s), 2097152 byte(s)`. Returned 8 recently denied dockets (several OT2026 applications, e.g. 26A857, 26A873, 26A855, 26A861); generic, not used beyond confirming routine denials.
- No CourtListener MCP calls and no web searches.
