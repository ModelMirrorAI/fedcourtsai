# Evaluator Retrieval Log (`gemini-judge`, `20261208T154346Z`)

## 1. Statpack History Reconstruction (`fedcourts statpack-at`)

- `UV_NO_CACHE=1 uv run --no-sync fedcourts statpack-at data/cases/scotus/73539054/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
  - Reconstructed statpack build `ca0c9e1a49e2` (`ca0c9e1a49e292692bdc5b092cd9f868561169b8`, digest `sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, landed `2026-11-09T14:37:29+00:00`).
- `UV_NO_CACHE=1 uv run --no-sync fedcourts statpack-at data/cases/scotus/73539054/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
  - Confirmed identical build `ca0c9e1a49e2`.
- `UV_NO_CACHE=1 uv run --no-sync fedcourts statpack-at data/cases/scotus/73539054/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
  - Confirmed identical build `ca0c9e1a49e2`.

## 2. Corpus CLI Lookups (`fedcourts`)

- `UV_NO_CACHE=1 uv run --no-sync fedcourts paths --court scotus --docket 73539054 --event evt-order-relist-disposition --role evaluator` (re-issued after checking `--help` following an initial `--actor`/`--run` flag error)
  - Resolved paths for `scotus/73539054` and `outcome.json` (no ranged corpus reads).
- `UV_NO_CACHE=1 uv run --no-sync fedcourts query --court scotus --docket-number 25-1422`
  - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
  - Confirmed resolved corpus metadata for `scotus/73539054` (`disposition: "denied"`, `date_cert_denied: "2026-12-07"`, `distribution_count: 3`, `originating_court: "cadc"`, `originating_docket_number: "24-1224, 24-1225"`).
- `UV_NO_CACHE=1 uv run --no-sync fedcourts query --court scotus --docket-number 25-567`
  - Executed immediately after `25-1422` against the warmed local corpus service cache (`0 GET(s), 0 byte(s)` additional ranged transfer) to confirm companion *Verizon Communications Inc. v. FCC* corpus row metadata.

## 3. CourtListener MCP Lookups (Citation Verification)

Used strictly to verify external appellate citations asserted in `gemini-baseline`'s `reasoning.md`:

1. `mcp_courtlistener_search(type="o", citation="158 F.4th 189", fields=["caseName", "citation", "court_id", "dateFiled"])` → `0` results (`query_id: "1fac9971"`).
2. `mcp_courtlistener_search(type="o", citation="156 F.4th 86", fields=["caseName", "citation", "court_id", "dateFiled"])` → `1` result: *Verizon Communications Inc. v. Federal Communications Commission*, `156 F.4th 86` (`ca2`, filed `2025-09-10`, `query_id: "2e16a003"`).
3. `mcp_courtlistener_search(type="o", citation="151 F.4th 347", fields=["caseName", "citation", "court_id", "dateFiled"])` → `1` result: *Sprint Corporation v. FCC*, `151 F.4th 347` (`cadc`, filed `2025-08-15`, `query_id: "d803ec45"`).
4. `mcp_courtlistener_search(type="o", court="ca1", case_name="T-Mobile USA v. FCC", fields=["caseName", "citation", "court_id", "dateFiled"])` → `0` results (`query_id: "ef218930"`).
5. `mcp_courtlistener_search_document(opinion_id=11337518, query="158 F.4th")` → `"No text is available for this document."`
6. `mcp_courtlistener_search_document(opinion_id=11337518, query="First Circuit")` → `"No text is available for this document."`
7. `mcp_courtlistener_search(type="o", court="ca1", case_name="Federal Communications Commission", filed_after="2025-01-01", fields=["caseName", "citation", "court_id", "dateFiled"])` → `0` results (`query_id: "c9bef86d"`).
8. `mcp_courtlistener_search(type="o", court="ca1", case_name="T-Mobile", filed_after="2025-01-01", fields=["caseName", "citation", "court_id", "dateFiled"])` → `0` results (`query_id: "ca86d96e"`).

## 4. Web Searches

None.
