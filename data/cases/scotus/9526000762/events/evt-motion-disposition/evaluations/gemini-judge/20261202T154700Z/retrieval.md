# Evaluator Retrieval Log — `scotus/9526000762` / `evt-motion-disposition`

## Pipeline & Corpus CLI Calls

1. `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run fedcourts paths --court scotus --docket 9526000762 --event evt-motion-disposition --role evaluator --predictor codex-baseline`
   - Result: CLI usage error (`No such option: --predictor`); checked `fedcourts paths --help` and re-ran without `--predictor`.
2. `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run fedcourts paths --court scotus --docket 9526000762 --event evt-motion-disposition --role evaluator`
   - Result: Resolved `case_id` (`scotus/9526000762`), `corpus` (`corpus/corpus.db`), `event`, and `outcome` paths.
3. `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run fedcourts statpack-at data/cases/scotus/9526000762/record/blinded/<alias>/ --ref origin/main` (run on `codex-baseline`, `gemini-baseline`, `claude-baseline`, plus `--out-dir /tmp/statpack-at/codex-baseline`)
   - Result: All three candidates anchored against statpack build `81baa3c7cb093f88431da08b341dd98cb21298a7` (`sha256:76409158d6699efccd41f2a12dc63b157ef05e500bece67d03a42949643cfa5e`, landed `2026-12-01T21:04:57+00:00`), whereas the checked-out `metrics/statpack.json` at grading had digest `sha256:0558932c2662072bf82a1f97b92f9f3c753571b903bc03d91e300a45f6233a0e`. Confirmed `OT2016–OT2025` `finer_*` counts in `81baa3c7cb09` (`156 / 1,337`, `private` × `capital` `10 / 288`, `unparsed` `1` in OT2017 and `15` in OT2016).
4. `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run fedcourts query --court scotus --era 2020s --disposition denied --include-applications --decided-before 2026-12-01 --limit 25`
   - Stderr: `ranged corpus reads: 13 GET(s), 3407872 byte(s)`
   - Result: 25 recent resolved denied SCOTUS rows prior to `2026-12-01`, verifying prior denied substantive/capital applications cited in candidate reasoning.

## CourtListener MCP Lookups

1. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=182097, fields=["id", "case_name", "date_filed", "citations"])`
   - Result: Verified *Gonzalez v. Secretary, Florida Department of Corrections*, 629 F.3d 1219 (11th Cir. Jan. 3, 2011).
2. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=2771250, fields=["id", "case_name", "date_filed", "citations"])`
   - Result: Verified *Christeson v. Roper*, 135 S. Ct. 891 / 574 U.S. 373 (Jan. 20, 2015).

## Web Searches

- None.
