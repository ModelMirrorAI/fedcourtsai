# Evaluator Retrieval Log — `scotus/73278510` / `evt-order-judgment` (`gemini-judge`, `20261226T154344Z`)

## Local & CLI lookups

- **Provisioned cell & repository inputs:** Read `.github/prompts/evaluate.md`, schemas (`schemas/evaluation.schema.json`, `schemas/agent_flags.schema.json`, `schemas/agent_tooling.schema.json`), pipeline reference helpers/docs (`src/fedcourtsai/pipeline/evaluate.py`, `src/fedcourtsai/pipeline/base_rates.py`, `src/fedcourtsai/pipeline/justices.py`, `docs/outcome-decomposition.md`), `config/tracking.yaml`, `metrics/statpack.md`, `metrics/statpack.json`, `event.yaml`, `outcome.json`, `record/context.json`, `record/documents/questions-presented.txt`, `record/documents/documents.json`, `record/snapshots/2026-12-15.json`, `record/opinion/opinion.json`, `record/opinion/writings.json`, `record/opinion/majority-opinion.txt`, `record/opinion/writings/OT2026-3/02-concurrence.txt`, and all staged candidate artifacts under `record/blinded/{codex-baseline,gemini-baseline,claude-baseline}/`.
- **Historical statpack reconstruction (`fedcourts statpack-at`):** Ran `uv run fedcourts statpack-at data/cases/scotus/73278510/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` for `codex-baseline`, `gemini-baseline`, and `claude-baseline` to verify the statpack build in force at prediction run `20260816T173750Z` (all three resolved uniquely to commit `ab6fb84c09a602f661fc4b436c922fdc8de9c7fc`, `sha256:f8abdb31530370551ced5a16ef3db2ecf512b450e040799d9ec5d03b7b9f48c4`, landed `2026-08-15T14:36:32-04:00`).
- **Path verification (`fedcourts paths`):** Ran `uv run fedcourts paths --court "scotus" --docket "73278510" --event "evt-order-judgment" --role evaluator`.
- **Corpus queries (`fedcourts query` / `fedcourts open-events`):** None (`ranged corpus reads:` none).

## External lookups

- **CourtListener MCP:** None.
- **Web search:** None.
