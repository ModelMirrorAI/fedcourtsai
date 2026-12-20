# Evaluator Retrieval Log — `gemini-judge` (`20261208T154346Z`)

## Local & Provisioned Inputs Read

- Evaluation contract and schemas: `.github/prompts/evaluate.md`, `schemas/evaluation.schema.json`, `schemas/agent_tooling.schema.json`, `schemas/agent_flags.schema.json`, `config/evaluators.yaml`, `docs/salience.md`.
- Event, outcome, and case record for `scotus/73514289` (`evt-petition-disposition`):
  - `events/evt-petition-disposition/event.yaml` and `outcome.json`
  - `record/context.json` and `record/snapshots/2026-12-07.json`
  - `record/documents/documents.json`, `questions-presented.txt`, and targeted sections of `petition.txt` (including appended First Circuit opinion `Pet. App. 35a-37a`), `brief-in-opposition.txt`, and `cert-reply.txt`.
  - Staged blinded candidate artifacts under `record/blinded/{gemini-baseline,claude-baseline,codex-baseline}/` (`prediction.json`, `reasoning.md`, `predicted_reasoning.md`, `retrieval.md`, `retrieval_log.json`).
- Prediction-time statpack reconstruction:
  - Ran `fedcourts statpack-at data/cases/scotus/73514289/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`, resolving build `a14b36a1e190a86d6a01df2ce410f5f9e54fb98b` (`landed_at: 2026-10-12T17:55:06-04:00`, shared by all three candidates' `run_id = 20261013T174813Z`), to audit each candidate's cited base-rate figures against the exact statpack committed at prediction time.

## External Retrieval (CourtListener MCP)

1. **`courtlistener.search_document`** (`opinion_id = 9433803`, `query = "clearly unreasonable"`):
   - Verified the primary-authority pincite in *Davis v. Monroe County Board of Education*, 526 U.S. 629, 648–49 (1999), cited by the parties and by `codex-baseline`, confirming that *Davis* both defines deliberate indifference as a response `"clearly unreasonable in light of the known circumstances"` (p. 648) and expressly states that `"on a motion to dismiss, for summary judgment, or for a directed verdict"` a court may `"identify a response as not 'clearly unreasonable' as a matter of law"` (p. 649).

No web search (`websearch.web_search`) and no `fedcourts query` corpus-database calls were needed or run.
