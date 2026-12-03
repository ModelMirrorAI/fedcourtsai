# Evaluator Retrieval Log (`scotus/9526000762` — `evt-brief-response-disposition`)

- **Local workspace and provisioned cell inputs read:**
  - `.github/prompts/evaluate.md`, `schemas/evaluation.schema.json`, `schemas/agent_flags.schema.json`, `schemas/agent_tooling.schema.json`
  - `metrics/statpack.md` and `metrics/statpack.json`
  - `data/cases/scotus/9526000762/events/evt-brief-response-disposition/event.yaml` and `outcome.json` (plus sibling `evt-motion-disposition/event.yaml` and `outcome.json` for case-trajectory context)
  - `data/cases/scotus/9526000762/record/context.json`, `record/snapshots/2026-12-02.json`, `record/documents/documents.json`, `record/documents/application.txt`, and `record/documents/application-response.txt`
  - Blinded candidate directories under `data/cases/scotus/9526000762/record/blinded/{claude-baseline,gemini-baseline,codex-baseline}/` (`prediction.json`, `reasoning.md`, `predicted_reasoning.md`, `retrieval.md`, `retrieval_log.json`)
- **CLI verification commands run:**
  - `uv run --no-sync fedcourts paths --court scotus --docket 9526000762 --event evt-brief-response-disposition --role evaluator` — verified target cell paths.
  - `uv run --no-sync fedcourts statpack-at data/cases/scotus/9526000762/record/blinded/claude-baseline/prediction.json --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/claude-baseline` — materialized pinned statpack build `81baa3c7cb09` (`sha256:76409158d6699efccd41f2a12dc63b157ef05e500bece67d03a42949643cfa5e`, shared by all three candidates) and verified byte-identity with `metrics/statpack.json` at `HEAD`.
- **Corpus queries / external tools:**
  - No `fedcourts query` or `fedcourts open-events` corpus queries were needed (`0` corpus queries).
  - No CourtListener MCP calls or web searches were executed during evaluation.
