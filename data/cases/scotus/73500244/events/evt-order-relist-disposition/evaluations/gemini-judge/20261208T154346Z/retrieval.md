# Evaluator Retrieval Log (`scotus/73500244` — `evt-order-relist-disposition`)

## 1. Historical Statpack Reconstruction (`fedcourts statpack-at`)

- `UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts statpack-at data/cases/scotus/73500244/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
  - Resolved `run_id = 20261109T212928Z`, `statpack_digest = sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, `build_sha = ca0c9e1a49e292692bdc5b092cd9f868561169b8` (`alternative_sha = null`).
- `UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts statpack-at data/cases/scotus/73500244/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
  - Resolved the same build `ca0c9e1a49e292692bdc5b092cd9f868561169b8`.
- `UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts statpack-at data/cases/scotus/73500244/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
  - Resolved the same build `ca0c9e1a49e292692bdc5b092cd9f868561169b8`.

## 2. Corpus Lookups (`fedcourts query`)

- `UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts query --court scotus --docket-number 25-7371` (invoked twice: first alongside `statpack.md` inspection, then standalone to capture stderr transfer line cleanly)
  - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)` (warm local corpus service cache on standalone re-run)
  - Result: Returned `scotus/73338271` (*Travis McMichael v. United States*, No. 25-7371), verifying `distributed_for_conference = "2026-10-16"`, `distribution_count = 1`, `date_cert_denied = "2026-10-19"`, `disposition = "denied"`.

## 3. CourtListener MCP Lookups

- `mcp_courtlistener_search_document` (`opinion_id = 11071905`, `query = "hold only"`, `snippet_size = 800`)
  - Result: Returned `"No text is available for this document."`
- `mcp_courtlistener_search_document` (`opinion_id = 11203410`, `query = "dissenting"`, `snippet_size = 600`)
  - Result: Returned `"No text is available for this document."`
- `mcp_courtlistener_analyze_citations` (`text = "United States v. Prochilo, 629 F.3d 264 (1st Cir. 2011); United States v. McHenry, 97 F.3d 125 (6th Cir. 1996); United States v. Mandel, 647 F.3d 710 (7th Cir. 2011); United States v. Vega-Castillo, 548 F.3d 980 (9th Cir. 2008); United States v. Evans, 476 F.3d 1176 (11th Cir. 2007)."`)
  - Result: Verified all 5 reporter strings to clusters (`182689`, `727242`, `222099`, `78190`, `77563`).
- `mcp_courtlistener_search` (`type = "o"`, `citation = "548 F.3d 980"`, `fields = ["caseName", "court", "citation", "snippet"]`)
  - Result: Confirmed *United States v. Vega-Castillo*, 548 F.3d 980, is an Eleventh Circuit decision (`Court of Appeals for the Eleventh Circuit`), refuting `gemini-baseline`'s `(9th Cir. 2008)` attribution.
- `mcp_courtlistener_search` (`type = "o"`, `citation = "629 F.3d 264"`, `fields = ["caseName", "court", "citation", "snippet"]`)
  - Result: Confirmed *United States v. Prochilo*, 629 F.3d 264 (`Court of Appeals for the First Circuit`).

## 4. Web Searches

- None. (Consistent with the prompt contract, Justice Gorsuch's detached statement PDF on `supremecourt.gov` was not fetched externally.)
