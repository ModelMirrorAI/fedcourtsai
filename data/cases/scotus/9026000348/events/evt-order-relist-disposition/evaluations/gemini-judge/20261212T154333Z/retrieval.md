# Evaluator Retrieval Log

- `uv run fedcourts statpack-at data/cases/scotus/9026000348/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` (and identical checks for `gemini-baseline` and `claude-baseline`) — resolved placement statpack build `17af8b835a9e` (`sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`), verified byte-identical to the committed `metrics/statpack.json`.
- `uv run fedcourts query --court scotus --docket-number 26-304` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Verified companion case *United States v. Devonte Devon Jackson, et al.*, `scotus/9026000304` (`originating_court: "ca9"`, `date_filed: "2026-09-08"`, `distribution_count: 2`, `date_cert_granted: "2026-12-11"`, `disposition: "granted"`).
- No CourtListener MCP calls and no web searches.
