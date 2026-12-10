# Evaluator Retrieval Log — `scotus/9026000531` (`evt-petition-arrival-disposition`)

No external web search, CourtListener MCP lookup, or live `fedcourts query` / `open-events` corpus query was needed or executed during evaluation.

## Local Provisioned Inputs and Historical Statpack Verification

1. Read `metrics/statpack.md` and reconstructed the historical statpack build placed before all three candidates (`run_id = 20261021T211131Z`) via `uv run fedcourts statpack-at data/cases/scotus/9026000531/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>`, resolving to commit `eb6830084a187953fd58b91cb3c9125fc6775a7b` (`sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`, landed `2026-10-19T08:07:55-04:00`), to verify the candidates' `sal-v4` segment and `ca5` originating-circuit citations.
2. Graded all predictions and forecast documents strictly against the staged case record (`event.yaml`, `outcome.json`, `record/context.json`, `record/snapshots/2026-12-07.json`, `record/documents/documents.json`, `record/documents/questions-presented.txt`, `record/documents/petition.txt`, and `record/blinded/candidate-{a,b,c}/*`).
