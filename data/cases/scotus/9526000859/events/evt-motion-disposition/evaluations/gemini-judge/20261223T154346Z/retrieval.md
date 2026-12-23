# Evaluator Retrieval Log (`scotus/9526000859`, `evt-motion-disposition`, `gemini-judge`, `20261223T154346Z`)

All lookups performed beyond the staged case/event files (`event.yaml`, `outcome.json`, `record/context.json`, `record/snapshots/2026-12-23.json`, `record/documents/documents.json`, `record/documents/application.txt`, `record/blinded/candidate-{a,b,c}/*`) and committed repository reference files (`metrics/statpack.md`, `metrics/statpack.json`, `schemas/*.json`) are recorded below. No web searches or CourtListener MCP lookups were required.

## 1. Prediction-Time Statpack Reconstruction (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9526000859/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
  - Resolved `run_id: 20261216T030317Z`, `build_sha: 6189fd055f412363b91a3f70538418ed7ff85376` (`landed_at: 2026-12-14T06:07:38+00:00`, `digest: sha256:351c6b3d1145245d70d2d84589afd6ccc750e468efaa225785dacf02e4241cf0`).
- `uv run fedcourts statpack-at data/cases/scotus/9526000859/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
  - Resolved `build_sha: 6189fd055f412363b91a3f70538418ed7ff85376` (`sha256:351c6b3d1145245d70d2d84589afd6ccc750e468efaa225785dacf02e4241cf0`).
- `uv run fedcourts statpack-at data/cases/scotus/9526000859/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
  - Resolved `build_sha: 6189fd055f412363b91a3f70538418ed7ff85376` (`sha256:351c6b3d1145245d70d2d84589afd6ccc750e468efaa225785dacf02e4241cf0`).

## 2. Corpus Context Verification (`fedcourts paths` and `fedcourts query`)

- `uv run fedcourts paths --court scotus --docket 9526000859 --event evt-motion-disposition --role evaluator`
  - Local path verification helper (no corpus transfer line).
- `uv run fedcourts query --court scotus --docket-number 18A1230 --decided-before 2026`
  - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
  - Verified candidate-cited prior application `18A1230` (*Anesh Gupta v. William P. Barr, Attorney General*, decided `2019-05-31`, `disposition: "denied"`, `referred_to_court: false`, `response_requested: false`, `amicus_briefs: 0`).
- `uv run fedcourts query --court scotus --docket-number 21A190 --decided-before 2026`
  - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
  - Verified candidate-cited prior application `21A190` (*Anesh Gupta v. Merrick B. Garland, Attorney General, et al.*, decided `2022-01-10`, `disposition: "denied"`, `referred_to_court: true`, `response_requested: false`, `amicus_briefs: 0`).
- `uv run fedcourts query --court scotus --docket-number 26A752 --decided-before 2026-12-04`
  - `ranged corpus reads: 0 GET(s), 0 byte(s)` (run both chained with the preceding invocations and standalone to read its exact transfer line; verified `26A752`, *William L. Armstrong, III v. Alter Trading Corporation, et al.*, decided `2026-11-30`, `disposition: "denied"`, `referred_to_court: false`, `response_requested: false`, `amicus_briefs: 0`).
- `uv run fedcourts query --court scotus --docket-number 26-5900`
  - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
  - Verified corpus metadata for linked certiorari docket `26-5900` (*Anesh Gupta v. Walt Disney Company, et al.*, `date_filed: "2026-10-22"`, `distributed_for_conference: "2027-01-08"`, `distribution_count: 1`, `cvsg_date: null`, `disposition: null`).
