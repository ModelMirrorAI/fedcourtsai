# Evaluator Retrieval Log — `scotus/9526000752` (`evt-motion-disposition`, `gemini-judge` / `20261202T154700Z`)

## 1. Local Artifacts Read

- Read `.github/prompts/evaluate.md`, `schemas/evaluation.schema.json`, `schemas/agent_flags.schema.json`, `schemas/agent_tooling.schema.json`, and `config/evaluators.yaml`.
- Read `data/cases/scotus/9526000752/events/evt-motion-disposition/event.yaml` and `outcome.json`.
- Read `data/cases/scotus/9526000752/record/context.json`, `record/snapshots/2026-12-02.json`, `record/documents/documents.json`, `record/documents/application.txt`, and `summaries/2026-11-27.md`.
- Read all staged candidate artifacts under `data/cases/scotus/9526000752/record/blinded/{gemini-baseline,claude-baseline,codex-baseline}/` (`prediction.json`, `reasoning.md`, `predicted_reasoning.md`, `retrieval.md`, `retrieval_log.json`).
- Read `metrics/statpack.md` (interim-docket and `"Substantive applications by applicant class"` sections) to verify the empirical base-rate figures cited in the candidates' `reasoning.md` documents.

## 2. Corpus CLI (`fedcourts query`)

- None executed (candidates' statpack citations were verified directly against `metrics/statpack.md`).

## 3. CourtListener MCP Verification Lookups

Used solely to verify lower-court RECAP filings cited in the candidates' `reasoning.md` analyses (forecast-document grading in `predicted_reasoning_quality` relied exclusively on the staged record):

1. `mcp_courtlistener_search(type="rd", court="ca7", docket_number="26-2488", order_by="entry_date_filed asc", num_results=30, fields=["id", "docket_id", "document_number", "entry_date_filed", "description"])`
   - Verified all 25 docket entries (`Dkt. 1`–`25`, July 16, 2026 – Nov. 24, 2026) in *William Armstrong, III v. Alter Trading Corporation*, Seventh Circuit No. `26-2488` (`docket_id: 73637122`), confirming non-service of appellees (`Dkt. 2`), the Oct. 14 denial of a stay of the sanction (`Dkt. 19`), the Nov. 10 IFP and counsel orders (`Dkt. 20`, `Dkt. 21`), and the Nov. 20–24 stay motion, denial, $605 fee payment notice, and briefing-complete order (`Dkt. 22`–`25`).
2. `mcp_courtlistener_read_document(recap_document_id=480922795, chunk_index=0)` and `mcp_courtlistener_read_document(recap_document_id=480922795, chunk_index=[1, 2])`
   - Read the full text (20,957 chars across 3 chunks) of the May 29, 2026 dismissal-and-sanctions order (`Dkt. 12`) in *Armstrong v. Alter Trading Corporation*, E.D. Wis. No. `2:25-cv-01702-JPS`, verifying the independent Rule 8 and frivolousness dismissal grounds, the $500 monetary sanction, and the *Support Systems Int'l, Inc. v. Mack* filing bar and its carve-outs.

## 4. Web Searches

- None executed.
