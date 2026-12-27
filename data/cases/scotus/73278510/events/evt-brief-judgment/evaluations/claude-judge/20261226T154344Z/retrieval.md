# Retrieval

No corpus query, CourtListener lookup or web search was run. Beyond the provisioned per-case inputs (event, outcome, blinded candidates, staged opinion and concurrence) I read:

- `metrics/statpack.md`, "The merits docket (granted cases)" section, to describe the stamped merits baseline's coverage.
- `src/fedcourtsai/pipeline/evaluate.py` (`vote_accuracy`, `bench_vote_accuracy`) and `src/fedcourtsai/schemas.py` (`VoteValue`) to match the vote-scoring definition.
- `schemas/evaluation.schema.json`, `schemas/agent_tooling.schema.json`, `schemas/agent_flags.schema.json`.
