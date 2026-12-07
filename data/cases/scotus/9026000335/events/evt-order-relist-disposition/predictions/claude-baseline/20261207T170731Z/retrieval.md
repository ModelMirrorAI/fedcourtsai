# Retrieval log

Beyond the provisioned inputs:

- `metrics/statpack.md`, section "Cert petitions by relist count (paid scored segment)" (read for the relist cross-check).
- `uv run fedcourts query --help`
- `uv run fedcourts query --court scotus --docket-number 24-433` : `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Returned HISA v. NHBPA, disposition gvr, distribution_count 3.
- `uv run fedcourts query --court scotus --docket-number 24-429` : `ranged corpus reads: 0 GET(s), 0 byte(s)`. FTC v. NHBPA, gvr.
- `uv run fedcourts query --court scotus --docket-number 24-472` : `0 GET(s), 0 byte(s)`. NHBPA v. HISA, gvr.
- `uv run fedcourts query --court scotus --docket-number 24-465` : `0 GET(s), 0 byte(s)`. Texas v. Black (prior round of this dispute), gvr.
- `uv run fedcourts query --court scotus --docket-number 24-489` : `0 GET(s), 0 byte(s)`. Gulf Coast Racing v. HISA, gvr.
- `uv run fedcourts query --court scotus --docket-number 23-402` : `1 GET(s), 262144 byte(s)`. Oklahoma v. United States; row returned, disposition not inspected.
- `uv run fedcourts query --court scotus --disposition gvr --limit 3` : `26 GET(s), 6815744 byte(s)`. Three unrelated GVR rows; not used.
- The five 24-xxx lookups were then repeated once to print the disposition fields (read-stats lines suppressed on that pass).

No CourtListener MCP calls and no web searches.
