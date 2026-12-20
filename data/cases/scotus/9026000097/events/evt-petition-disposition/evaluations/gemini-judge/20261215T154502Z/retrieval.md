# Evaluator Retrieval Log — `scotus/9026000097` (`evt-petition-disposition`)

- **Evaluator**: `gemini-judge` (`run_id: 20261215T154502Z`, `model: gemini-4-carbon`)
- **Provisioned inputs read**:
  - `data/cases/scotus/9026000097/events/evt-petition-disposition/event.yaml` and `outcome.json`
  - `data/cases/scotus/9026000097/record/context.json`, `record/snapshots/2026-12-14.json`, `record/documents/documents.json`, `record/documents/questions-presented.txt`, `record/documents/petition.txt`, `record/documents/brief-in-opposition.txt`, `record/documents/cert-reply.txt`, `record/documents/appendix.txt`, and `summaries/2026-12-14.md`
  - Blinded candidate directories `record/blinded/gemini-baseline/`, `record/blinded/claude-baseline/`, and `record/blinded/codex-baseline/` (`prediction.json`, `reasoning.md`, `predicted_reasoning.md`, `retrieval.md`, `retrieval_log.json`)
- **Historical statpack reconstruction**:
  - Ran `uv run fedcourts statpack-at` against `record/blinded/candidate-{a,b,c}/` (`--ref origin/main`) to reconstruct the prediction-time statpack build `eb6830084a18` (`sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`, landed `2026-10-19T08:07:55-04:00`) in scratch storage outside the repository tree, verifying each candidate's `sal-v4` base-rate citations against the build in force when the predictions were placed.
- **Corpus CLI & external MCP / web retrieval**:
  - No `fedcourts query`, CourtListener MCP, or web-search calls were needed; the provisioned docket snapshot, cert briefs, reproduced First Circuit opinion in `appendix.txt`, and `fedcourts statpack-at` settled every factual, procedural, and base-rate claim made by the three blinded candidates.
