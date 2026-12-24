# Retrieval log

- `uv run fedcourts query --help` — read the filter surface.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error (unknown era token).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s` — returned recent granted priors (mostly federal-petitioner or heavily lawyered cases; none resembling this petition). stderr: `ranged corpus reads: 47 GET(s), 12320768 byte(s)`.
- `metrics/statpack.md` — salience band table (sal-v10), relist-count cut, originating-court cut (cafc).
- No CourtListener MCP call and no web search: the decision below was provisioned, it quotes the controlling precedent (*Haines v. West*), and no split is claimed that a lookup could test.
