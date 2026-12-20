# Retrieval Log (`scotus/9026000110`, `evt-petition-disposition`, `gemini-judge`, `20261215T154502Z`)

Lookups beyond the provisioned case inputs (`data/cases/scotus/9026000110/events/evt-petition-disposition/` and `data/cases/scotus/9026000110/record/`):

1. `metrics/statpack.md` and `metrics/statpack.json` — checked committed statpack (`sal-v10`) and confirmed it postdated the candidates' recorded `statpack_digest`.
2. `uv run fedcourts paths --court "scotus" --docket "9026000110" --event "evt-petition-disposition" --role evaluator` — resolved canonical case/event/outcome paths (no corpus transfer).
3. `uv run fedcourts statpack-at data/cases/scotus/9026000110/record/blinded/codex-baseline/ --ref origin/main --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/codex-baseline` — reconstructed historical statpack build `7ea07eba62d3` (`sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, shared by `codex-baseline`, `gemini-baseline`, and `claude-baseline`) and verified each candidate's cited `sal-v8` and originating-court base-rate figures against it.

No `fedcourts query` or `open-events` corpus lookups, no CourtListener MCP calls, and no web searches.
