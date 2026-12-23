# Retrieval log

Beyond the provisioned inputs, and `metrics/statpack.md` (interim section and applicant-class table):

1. `uv run fedcourts query --court scotus --disposition denied --include-applications --docket-number 26-6312`
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: no row for 26-6312 (note line: corpus holds no such number in scope).
2. `uv run fedcourts query --court scotus --era modern --disposition denied --limit 5`
   - Failed: usage error, `Unknown era 'modern'`. No transfer line.
3. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 6`
   - `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Result: six recent substantive applications, denied (e.g. Gupta v. Walt Disney Co., Fang v. Ma, In re Dependency of M.R., Rynn v. Jennings, Pidge v. Healey, Russell v. Calder). Used only as a sanity check on the pro se denial pattern.

Also ran `uv run fedcourts query --help` twice. No CourtListener MCP calls and no web searches.
