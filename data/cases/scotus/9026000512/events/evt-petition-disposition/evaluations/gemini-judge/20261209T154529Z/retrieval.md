# Evaluator Retrieval Log (`scotus/9026000512`, `evt-petition-disposition`)

## Statpack Historical Rebuild (`fedcourts statpack-at`)

- `UV_CACHE_DIR=/tmp/uv-cache uv run fedcourts statpack-at data/cases/scotus/9026000512/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
  - Resolved prediction-time statpack build `ca0c9e1a49e292692bdc5b092cd9f868561169b8` (`landed_at: 2026-11-09T14:37:29+00:00`, `digest: sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`), shared by all three candidates, to verify their cited base-rate counts against the pack in force when they ran.

## Corpus Queries (`fedcourts query`)

- `UV_CACHE_DIR=/tmp/uv-cache uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 5`
  - `ranged corpus reads: 8 GET(s), 2097152 byte(s)`
  - Returned 5 recent OT2026 SCOTUS cert denials for general docket context.

## CourtListener MCP Lookups

- `mcp_courtlistener_search(type="o", citation="451 U.S. 619", num_results=3, fields=["caseName", "citation", "dateFiled", "court"])` — initial citation lookup (returned F.2d/F.3d partial matches; refined by case name below).
- `mcp_courtlistener_search(type="o", citation="493 U.S. 342", num_results=3, fields=["caseName", "citation", "dateFiled", "court"])` — verified *Dowling v. United States*, 493 U.S. 342 (decided `1990-01-16`).
- `mcp_courtlistener_search(type="o", citation="585 U.S. 493", num_results=3, fields=["caseName", "citation", "dateFiled", "court"])` — verified *Currier v. Virginia*, 585 U.S. 493 (decided `2018-06-22`).
- `mcp_courtlistener_search(type="o", case_name="Flynt v. Ohio", court="scotus", num_results=2, fields=["caseName", "citation", "dateFiled"])` — verified *Flynt v. Ohio*, 451 U.S. 619 (decided `1981-05-18`).
- `mcp_courtlistener_search(type="o", case_name="Adel v. Hannah", num_results=2, fields=["caseName", "citation", "dateFiled", "court"])` — verified *State ex rel. Adel v. Hon. Hannah Jr. / Ashley Buckman*, 249 Ariz. 537, 472 P.3d 1100 (Arizona Supreme Court, decided `2020-09-25`).

## Web Searches

- None.
