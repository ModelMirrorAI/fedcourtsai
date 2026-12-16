# Retrieval Log — `scotus/9026000257` (`evt-petition-disposition` / `gemini-judge` / `20261215T154502Z`)

Beyond the provisioned case record (`event.yaml`, `outcome.json`, `record/context.json`, `record/snapshots/2026-12-14.json`, `record/documents/*`, and `record/blinded/candidate-{a,b,c}/*`):

## `fedcourts` CLI Calls

1. `uv run fedcourts paths --court "scotus" --docket "9026000257" --event "evt-petition-disposition" --role evaluator`
   - Metadata/path check (`case_id: scotus/9026000257`); no corpus HTTP transfer line.
2. `uv run fedcourts statpack-at data/cases/scotus/9026000257/record/blinded/candidate-{a,b,c}/ --ref origin/main --out-dir /tmp/statpack-at/candidate-{a,b,c}`
   - Rebuilt prediction-time statpack build `00ea7cdbd8989e73b87639116ddb40db43645fd1` (`digest: sha256:d005407bc5e0e7667224a404346e1bcb4502721df88b4e2ef618d8f8484c0767`, landed `2026-11-25T15:04:30+00:00`) for all three candidates (`run_id: 20261126T141900Z`) to verify their cited statpack counts and percentages accurately; no corpus HTTP transfer line.
3. `uv run fedcourts query --help`
   - Inspected CLI options; no corpus HTTP transfer line.
4. `uv run fedcourts query --court scotus --docket-number 25-1360`
   - Transfer line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned: 1 row (`case_id: scotus/73500261`, *Cade Brumley, Superintendent, Louisiana State Education, et al. v. Darcy Roake, et al.*, docket `25-1360`, confirming companion procedural history and December 14, 2026 cert denial at `distribution_count = 3`).

## External / MCP Calls

- None needed; all authority citations, docket entries, and outcome facts were verifiable directly from the staged brief/appendix texts, snapshot `2026-12-14.json`, `outcome.json`, rebuilt statpack `00ea7cdbd898`, and the local corpus query above.
