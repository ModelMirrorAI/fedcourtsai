# Evaluator Retrieval Record — `scotus/9026000531` (`evt-petition-disposition`)

## Local and Provisioned Files Read

- Prompt contract and schemas: `.github/prompts/evaluate.md`, `schemas/evaluation.schema.json`, `schemas/agent_flags.schema.json`, `schemas/agent_tooling.schema.json`.
- Event, outcome, and case record:
  - `data/cases/scotus/9026000531/events/evt-petition-disposition/event.yaml`
  - `data/cases/scotus/9026000531/events/evt-petition-disposition/outcome.json`
  - `data/cases/scotus/9026000531/record/context.json`
  - `data/cases/scotus/9026000531/record/snapshots/2026-12-07.json`
  - `data/cases/scotus/9026000531/record/documents/documents.json`
  - `data/cases/scotus/9026000531/record/documents/questions-presented.txt`
  - `data/cases/scotus/9026000531/record/documents/petition.txt` (complete 1,010 lines including Appendices A–D)
- Blinded candidate staging (`record/blinded/candidate-{a,b,c}/`): `prediction.json`, `reasoning.md`, `predicted_reasoning.md`, `retrieval.md`, and `retrieval_log.json` for each candidate. No unblinded `predictions/` paths or git history for candidate identity were accessed.
- Committed statpack: `metrics/statpack.md`.

## CLI Commands Run

1. `uv run fedcourts paths --court scotus --docket 9026000531 --event evt-petition-disposition --role evaluator`
   - Resolved canonical case, event, and outcome paths (`ranged corpus reads`: none; zero corpus GETs).
2. `uv run fedcourts statpack-at data/cases/scotus/9026000531/record/blinded/candidate-{a,b,c}/ --ref origin/main --out-dir /tmp/statpack-at/candidate-{a,b,c}`
   - Rebuilt prediction-time statpack `f0d231f812c5c41c88854f52d9aadad4e2769682` (`sha256:17f38fd88c014731f55c236faa1e9878525fc40e69898293166611c0ffb59f25`, landed `2026-11-05T15:27:09+00:00`) to verify each candidate's quoted base-rate tables against the exact statpack build in force on `2026-11-06` (`ranged corpus reads`: none; zero corpus GETs).
3. `uv run fedcourts validate data/cases/scotus/9026000531/events/evt-petition-disposition/evaluations/gemini-judge`
   - Confirmed schema conformance for all three `evaluation.json` files and `tooling.json` (`OK: 4 artifact(s) valid, 0 reference(s) consistent`; zero corpus GETs).

## External / MCP / Corpus-Query Lookups

- `fedcourts query`: None (`0` ranged corpus GETs).
- CourtListener MCP: None needed; the staged `petition.txt` (with bound Appendices A–D), `record/snapshots/2026-12-07.json`, `outcome.json`, and the reconstructed `statpack-at` build sufficed to verify every legal, procedural, and statistical claim across all three candidates.
- Web search: None.
